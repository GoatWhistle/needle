from dataclasses import dataclass

from app.domain.evaluation import Card, Reference, reference_first
from app.usecase.fill_trace import fill_trace
from app.usecase.search_results import CompatibilityProof, SearchResult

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
    all_products = [p for g in result.groups for p in g.products if p.role != "requested"]
    requested = [p for g in result.groups for p in g.products if p.role == "requested"]
    if requested:
        source = requested[0]
        if (
            len(requested) != 1
            or result.groups[0].products[0] != source
            or source.family_id != result.intent.family_id
            or source.available
            or (source.in_stock is True and source.price_kopecks > 0)
            or source.compatibility
            or any(p.family_id == source.family_id for p in all_products)
        ):
            raise InvalidObservation("Invalid requested product outside the priced slots")
    if any(p.role == "unpriced" for p in all_products) and any(p.available for p in all_products):
        raise InvalidObservation("Result mixes unpriced and priced products")
    for group in result.groups:
        products = [p for p in group.products if p.role != "requested"]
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
    cards = tuple(
        Card(p.family_id, p.available, p.category_id, p.vendor_slug)
        for p in [*requested, *first_four]
    )
    matches = tuple(p.family_id for p in first_four if p.role in ("exact", "replacement"))
    return Observation(result.first_category, result.category_vendor, cards, matches), proofs
