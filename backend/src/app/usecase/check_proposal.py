import asyncio
from copy import copy
from uuid import uuid4

from app.domain.catalog import available
from app.domain.catalog_identity import catalog_key
from app.domain.errors import DomainError
from app.domain.inference import JsonSchema
from app.domain.normalization import normalize
from app.domain.search_alias import SearchAlias
from app.domain.upsell import compatibility_attributes, coverage
from app.usecase.proposal_observation import (
    EvaluationCase,
    EvaluationCases,
    InvalidObservation,
    Observation,
    observe,
)
from app.usecase.search import Search
from app.usecase.search_results import CompatibilityProof

__all__ = [
    "FROZEN_SHA256",
    "CheckProposal",
    "EvaluationCase",
    "EvaluationCases",
    "InvalidObservation",
    "Observation",
    "observe",
]

FROZEN_SHA256 = "cfd939de9002e668a48592516183a674b410090bde266815c06f047c01a083cb"


class CheckProposal:
    def __init__(self, search: Search, cases: EvaluationCases) -> None:
        self.search = copy(search)
        self.search.tasks = None
        self.cases = cases
        self.baseline: dict[tuple[int, str], Observation] | None = None

    def batch(self) -> "CheckProposal":
        batch = copy(self)
        batch.baseline = {}
        return batch

    async def candidates(self, query: str) -> tuple[int, ...]:
        hits = await asyncio.to_thread(self.search.lexical.search, normalize(query), 24)
        families = self.search.catalog.families
        unique = dict.fromkeys(
            h.id
            for h in hits
            if h.kind == "family" and h.id in families and families[h.id].available_count
        )
        return tuple(unique)[:3]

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
        evidence = await self.inspect_candidate(alias, queries)
        return evidence if evidence and evidence["verified"] else None

    async def inspect_candidate(
        self, alias: SearchAlias, queries: tuple[str, ...]
    ) -> JsonSchema | None:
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
                key = (revision, query)
                before = self.baseline.get(key) if self.baseline is not None else None
                if before is None:
                    before = await self._observe(query, None)
                    if self.baseline is not None:
                        self.baseline[key] = before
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
        regressions: list[str] = []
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
                regressions.append(case.id)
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
            "regressions": regressions,
            "verified": new_hits > old_hits and not regressions,
            "frozen_cases": frozen,
        }
