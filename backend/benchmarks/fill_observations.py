from dataclasses import dataclass
from itertools import islice
from typing import TypedDict

from observations import Case


class Compatibility(TypedDict):
    source_family_id: int
    source_position_id: int
    target_family_id: int
    target_position_id: int
    rule_reason: str
    matched: dict[str, list[str]]


class TraceCard(TypedDict):
    family_id: int
    position_id: int
    role: str | None
    compatibility: Compatibility | None


class ComplementAudit(TypedDict):
    slot: int
    family_id: int
    position_id: int
    compatibility: Compatibility | None
    trace_product: TraceCard | None
    verified: bool


class Product(TraceCard):
    price_kopecks: int
    available: bool


class Group(TypedDict):
    label: str
    category_id: int | None
    products: list[Product]


class TraceGroup(TypedDict):
    label: str
    category_id: int | None
    products: list[TraceCard]


class Trace(TypedDict, total=False):
    top_four: list[TraceGroup]
    model_calls: int


class Result(TypedDict):
    engine: str
    query: str
    session_id: str
    groups: list[Group]
    trace: Trace


ROLES = ("exact", "replacement", "complement", "unpriced")


@dataclass(frozen=True, slots=True)
class GroupAudit:
    label: str
    category_id: int | None
    slots: list[Product]
    distinct_families: int
    priced_matches: int
    acceptable_families: list[int]
    acceptable_hits: list[int]
    complements: list[ComplementAudit]
    violations: list[str]


@dataclass(frozen=True, slots=True)
class CaseAudit:
    id: str
    query: str
    status: str
    acceptable: frozenset[int]
    groups: tuple[GroupAudit, ...] = ()
    violations: tuple[str, ...] = ()
    trace: Trace | None = None
    error: str | None = None

    @property
    def filled(self) -> bool:
        return bool(self.groups) and all(group.distinct_families == 4 for group in self.groups)

    @property
    def empty(self) -> bool:
        return self.status == "ok" and not any(group.slots for group in self.groups)

    @property
    def failed(self) -> bool:
        return self.status == "ok" and not any(group.priced_matches for group in self.groups)

    @property
    def shortfall(self) -> bool:
        return self.status == "ok" and (
            not self.groups or any(group.priced_matches < 4 for group in self.groups)
        )

    @property
    def eligible(self) -> bool:
        return bool(self.acceptable)

    @property
    def hit(self) -> bool:
        displayed = (product for group in self.groups for product in group.slots)
        return any(
            priced_match(product) and product["family_id"] in self.acceptable
            for product in islice(displayed, 4)
        )


def audit(case: Case, result: Result) -> CaseAudit:
    groups = result["groups"]
    trace = result["trace"]
    traced = trace.get("top_four")
    violations = []
    if traced is None:
        violations.append("missing trace.top_four")
    elif len(traced) != len(groups):
        violations.append(f"trace group count {len(traced)} differs from response {len(groups)}")
    if trace.get("model_calls") != 0:
        violations.append(f"expected trace.model_calls = 0, got {trace.get('model_calls')}")
    audits = tuple(
        audit_group(case, group, traced[index] if traced and index < len(traced) else None)
        for index, group in enumerate(groups)
    )
    products = [product for group in groups for product in group["products"]]
    if any(product["role"] == "unpriced" for product in products) and any(map(priced, products)):
        violations.append("unpriced and priced products coexist across the response")
    return CaseAudit(case.id, case.query, "ok", case.acceptable, audits, tuple(violations), trace)


def priced(product: Product) -> bool:
    return product["available"] is True and product["price_kopecks"] > 0


def priced_match(product: Product) -> bool:
    return product["role"] in ("exact", "replacement") and priced(product)


def trace_identity(product: TraceCard) -> TraceCard:
    return {
        "family_id": product["family_id"],
        "position_id": product["position_id"],
        "role": product["role"],
        "compatibility": product["compatibility"],
    }


def audit_group(case: Case, group: Group, trace: TraceGroup | None) -> GroupAudit:
    products = group["products"]
    requested = [p for p in products if p["role"] == "requested"]
    slots = [p for p in products if p["role"] != "requested"][:4]
    family_ids = {product["family_id"] for product in slots}
    violations = []
    if requested and (
        len(requested) != 1 or requested[0] is not products[0] or priced(requested[0])
    ):
        violations.append("invalid unavailable requested product")
    trace_matches = trace is not None and (trace["label"], trace["category_id"]) == (
        group["label"],
        group["category_id"],
    )
    traced = trace["products"] if trace_matches and trace is not None else []
    if len(slots) != len(family_ids):
        violations.append("duplicate families")
    ranks = [ROLES.index(role) for product in slots if (role := product["role"]) in ROLES]
    if ranks != sorted(ranks):
        violations.append("role order")
    if any(product["role"] == "unpriced" for product in slots) and any(
        priced(product) for product in slots
    ):
        violations.append("mixed priced and unpriced slots")
    if not trace_matches:
        violations.append("trace group missing or out of order")
    elif len(traced) != len(slots):
        violations.append(f"trace product count {len(traced)} differs from slots {len(slots)}")

    complements: list[ComplementAudit] = []
    for index, product in enumerate(slots):
        slot = index + 1
        record = traced[index] if index < len(traced) else None
        agrees = record is not None and trace_identity(product) == record
        if not agrees:
            violations.append(f"slot {slot}: trace product mismatch")
        role = product["role"]
        if role not in ROLES:
            violations.append(f"slot {slot}: unknown role {role!r}")
        elif priced(product) == (role == "unpriced"):
            violations.append(f"slot {slot}: role conflicts with price or availability")
        if role == "complement":
            reason = product["compatibility"]
            verified = agrees and verified_pair(product, reason)
            if not verified:
                violations.append(f"slot {slot}: complement lacks matching compatibility evidence")
            complements.append(
                {
                    "slot": slot,
                    "family_id": product["family_id"],
                    "position_id": product["position_id"],
                    "compatibility": reason,
                    "trace_product": record,
                    "verified": verified,
                }
            )
        elif product["compatibility"] is not None:
            violations.append(f"slot {slot}: unexpected compatibility evidence")

    acceptable = case.acceptable | frozenset(
        family_id
        for clarification in case.clarifications
        if clarification["category_id"] == group["category_id"]
        for family_id in clarification["acceptable_family_ids"]
    )
    hits = [
        product["family_id"]
        for product in slots
        if priced_match(product) and product["family_id"] in acceptable
    ]
    return GroupAudit(
        group["label"],
        group["category_id"],
        slots,
        len(family_ids),
        len({product["family_id"] for product in slots if priced_match(product)}),
        sorted(acceptable),
        list(dict.fromkeys(hits)),
        complements,
        violations,
    )


def verified_pair(product: Product, reason: Compatibility | None) -> bool:
    return (
        reason is not None
        and reason["source_family_id"] != 0
        and reason["source_family_id"] != product["family_id"]
        and reason["source_position_id"] != 0
        and reason["target_family_id"] == product["family_id"]
        and reason["target_position_id"] == product["position_id"]
        and bool(reason["rule_reason"].strip())
        and bool(reason["matched"])
        and all(values and any(values) for values in reason["matched"].values())
    )
