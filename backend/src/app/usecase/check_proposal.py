from copy import copy
from dataclasses import dataclass
from uuid import uuid4

from app.domain.catalog import available
from app.domain.catalog_identity import catalog_key
from app.domain.errors import DomainError
from app.domain.evaluation import Card, Reference, reference_first
from app.domain.inference import JsonSchema
from app.domain.search_alias import SearchAlias
from app.domain.upsell import compatibility_attributes, coverage
from app.usecase.fill_trace import fill_trace
from app.usecase.search import Search
from app.usecase.search_results import CompatibilityProof, SearchResult

FROZEN_SHA256 = "cfd939de9002e668a48592516183a674b410090bde266815c06f047c01a083cb"
ROLES = ("exact", "replacement", "complement", "unpriced")


@dataclass(frozen=True, slots=True)
class EvaluationCase:
    id: str
    query: str
    reference: Reference
    acceptable: frozenset[int]


@dataclass(frozen=True, slots=True)
class EvaluationCases:
    sha256: str
    cases: tuple[EvaluationCase, ...]


@dataclass(frozen=True, slots=True)
class Observation:
    first_category: int | None
    category_vendor: str | None
    cards: tuple[Card, ...]
    priced_matches: tuple[int, ...]

    def score(self, case: EvaluationCase) -> tuple[bool | None, int | None]:
        first = reference_first(
            case.reference,
            self.cards,
            first_category=self.first_category,
            category_vendor=self.category_vendor,
        )
        slots = len(case.acceptable.intersection(self.priced_matches)) if case.acceptable else None
        return first, slots


class InvalidObservation(ValueError):
    pass


def observe(result: SearchResult) -> tuple[Observation, list[CompatibilityProof]]:
    if result.engine != "smart" or result.trace.get("model_calls") != 0:
        raise InvalidObservation("Expected smart search without model calls")
    trace = fill_trace(result.groups, baseline=False)
    if any(result.trace.get(key) != value for key, value in trace.items()):
        raise InvalidObservation("Fill trace differs from displayed groups")
    proofs = []
    all_products = [p for g in result.groups for p in g.products]
    if any(p.role == "unpriced" for p in all_products) and any(p.available for p in all_products):
        raise InvalidObservation("Result mixes unpriced and priced products")
    for group in result.groups:
        products = group.products
        roles = [p.role for p in products]
        if len(products) > 4 or len({p.family_id for p in products}) != len(products):
            raise InvalidObservation("Invalid distinct-family count")
        if any(role not in ROLES for role in roles) or roles != sorted(roles, key=ROLES.index):
            raise InvalidObservation("Invalid fill role order")
        if group.shortfall != 4 - sum(role in ("exact", "replacement") for role in roles):
            raise InvalidObservation("Shortfall differs from priced matches")
        lead = products[0] if products and products[0].role in ("exact", "replacement") else None
        source_id = result.intent.family_id or (lead.family_id if lead else None)
        for p in products:
            priced = p.available and p.price_kopecks > 0
            if (p.role != "unpriced") != priced or (
                p.in_stock is not None and p.available != (p.in_stock and p.price_kopecks > 0)
            ):
                raise InvalidObservation("Fill role conflicts with price or stock")
            proof = p.compatibility
            if p.role == "complement":
                if (
                    not proof
                    or not proof.rule_reason.strip()
                    or not proof.matched
                    or (source_id is not None and proof.source_family_id != source_id)
                    or proof.source_family_id == p.family_id
                    or (proof.target_family_id, proof.target_position_id)
                    != (p.family_id, p.position_id)
                ):
                    raise InvalidObservation("Missing or inconsistent complement proof")
                proofs.append(proof)
            elif proof:
                raise InvalidObservation("Proof on a non-complement product")
    first_four = all_products[:4]
    cards = tuple(Card(p.family_id, p.available, p.category_id, p.vendor_slug) for p in first_four)
    matches = tuple(p.family_id for p in first_four if p.role in ("exact", "replacement"))
    return Observation(result.first_category, result.category_vendor, cards, matches), proofs


class CheckProposal:
    def __init__(self, search: Search, cases: EvaluationCases) -> None:
        self.search = copy(search)
        self.search.tasks = None
        self.cases = cases

    async def _revision(self) -> int:
        async with self.search.uow() as tx:
            return await tx.lexicon.revision()

    async def _proofs(self, proofs: list[CompatibilityProof]) -> None:
        ids = {fid for p in proofs for fid in (p.source_family_id, p.target_family_id)}
        families = self.search.catalog.families
        if not ids <= families.keys():
            raise InvalidObservation("Compatibility refers to an unknown family")
        async with self.search.uow() as tx:
            positions = {p.id: p for p in await tx.view.positions(sorted(ids))}
            rules = {
                (r.category_id, r.needed_category_id, r.reason)
                for r in await tx.view.rules(
                    sorted({families[p.source_family_id].category_id for p in proofs})
                )
            }
        for p in proofs:
            source, target = (
                positions.get(p.source_position_id),
                positions.get(p.target_position_id),
            )
            if (
                not source
                or not target
                or source.family_id != p.source_family_id
                or target.family_id != p.target_family_id
                or not available(target)
            ):
                raise InvalidObservation("Compatibility position differs from catalog")
            rule = (
                families[source.family_id].category_id,
                families[target.family_id].category_id,
                p.rule_reason,
            )
            required = compatibility_attributes(source.attributes)
            if (
                rule not in rules
                or not required.keys() & {"os", "platform"}
                or coverage(required, target.attributes) != p.matched
            ):
                raise InvalidObservation("Compatibility evidence differs from catalog")

    async def _observe(self, query: str, alias: SearchAlias | None) -> Observation:
        result = await self.search.execute(query, uuid4(), log=False, preview_alias=alias)
        if result.query != query:
            raise InvalidObservation("Response query differs from requested query")
        observation, proofs = observe(result)
        if proofs:
            await self._proofs(proofs)
        return observation

    async def evaluate(self, alias: SearchAlias, queries: tuple[str, ...]) -> JsonSchema | None:
        try:
            return await self._evaluate(alias, queries)
        except (InvalidObservation, DomainError, OSError):
            return None

    async def _evaluate(self, alias: SearchAlias, queries: tuple[str, ...]) -> JsonSchema | None:
        if (
            not queries
            or not alias.key
            or self.cases.sha256 != FROZEN_SHA256
            or len(self.cases.cases) != 64
        ):
            return None
        revision = await self._revision()
        pairs: dict[str, tuple[Observation, Observation]] = {}

        async def pair(query: str) -> tuple[Observation, Observation]:
            if query not in pairs:
                before = await self._observe(query, None)
                after = (
                    await self._observe(query, alias) if catalog_key(query) == alias.key else before
                )
                pairs[query] = (before, after)
            return pairs[query]

        old_hits = new_hits = 0
        cluster = []
        for query in queries:
            before, after = await pair(query)
            old_hits += alias.family_id in before.priced_matches
            new_hits += alias.family_id in after.priced_matches
            cluster.append(
                {
                    "query": query,
                    "before": list(before.priced_matches),
                    "after": list(after.priced_matches),
                }
            )
        if new_hits <= old_hits:
            return None
        first: dict[str, int] = {"before": 0, "after": 0, "total": 0}
        slots: dict[str, int] = {"before": 0, "after": 0, "total": 0}
        frozen = []
        for case in self.cases.cases:
            before, after = await pair(case.query)
            f0, s0 = before.score(case)
            f1, s1 = after.score(case)
            if (
                (f0 is None) != (f1 is None)
                or f0
                and not f1
                or s0 is not None
                and (s1 is None or s1 < s0)
            ):
                return None
            if f0 is not None:
                first["before"] += int(f0)
                first["after"] += int(bool(f1))
                first["total"] += 1
            if s0 is not None and s1 is not None:
                slots["before"] += s0
                slots["after"] += s1
                slots["total"] += 4
            frozen.append(
                {
                    "id": case.id,
                    "query": case.query,
                    "reference_first": [f0, f1],
                    "acceptable_slots": [s0, s1],
                }
            )
        if await self._revision() != revision:
            return None
        return {
            "dictionary_revision": revision,
            "eval_set_sha256": self.cases.sha256,
            "sample_size": len(frozen),
            "cluster": {
                "before": old_hits,
                "after": new_hits,
                "total": len(queries),
                "cases": cluster,
            },
            "reference_first": first,
            "acceptable_slots": slots,
            "regressions": [],
            "frozen_cases": frozen,
        }
