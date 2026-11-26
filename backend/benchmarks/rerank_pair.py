from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from math import isfinite
from typing import TypedDict

from fill_observations import audit, trace_identity
from fill_response import Result
from observations import Case

from app.domain.evaluation import Card, latency, ratio, reference_first


class Item(TypedDict):
    family_id: int
    position_id: int
    role: str
    available: bool
    category_id: int
    vendor_slug: str
    name: str
    vendor: str
    category: str


def reordered(items: list[Item], primary: int | None, scores: Mapping[int, float]) -> list[Item]:
    ordered = items.copy()
    for role in ("exact", "replacement"):
        indices = [
            i
            for i, item in enumerate(items[:4])
            if item["role"] == role and item["family_id"] != primary
        ]
        eligible = [items[i] for i in indices]
        if not all(isfinite(scores[p["position_id"]]) for p in eligible):
            raise ValueError("Non-finite model score")
        eligible.sort(key=lambda p: scores[p["position_id"]], reverse=True)
        for index, item in zip(indices, eligible, strict=True):
            ordered[index] = item
    return ordered


def reference_hit(
    case: Case, groups: list[list[Item]], category: int | None, vendor: str | None
) -> bool | None:
    cards = tuple(
        Card(p["family_id"], p["available"], p["category_id"], p["vendor_slug"])
        for group in groups
        for p in group
    )
    return reference_first(case.reference, cards, first_category=category, category_vendor=vendor)


def violations(case: Case, result: Result) -> list[str]:
    checked = audit(case, result)
    return [
        *checked.violations,
        *(message for group in checked.groups for message in group.violations),
    ]


@dataclass(slots=True)
class Pair:
    id: str
    query: str
    stratum: str
    first_category: int | None
    category_vendor: str | None
    primary: int | None
    before: bool | None
    after: bool | None
    first_before: int | None
    first_after: int | None
    inference_ms: float
    groups: list[dict[str, object]]
    before_violations: list[str]
    after_violations: list[str]


def summary(rows: Sequence[Pair]) -> dict[str, object]:
    known = sum(r.before is not None for r in rows)
    before = ratio((r.before for r in rows), known)
    after = ratio((r.after for r in rows), known)
    organizer = [r for r in rows if r.stratum == "organizer"]
    customer_hits = [r.id for r in organizer if r.before]
    lost = [r.id for r in organizer if r.before and not r.after]
    invalid = [r.id for r in rows if r.before_violations or r.after_violations]
    if len(organizer) != 10:
        raise ValueError("Expected ten organizer cases")
    same_denominator = all((r.before is None) == (r.after is None) for r in rows)
    return {
        "reference_first_before": asdict(before),
        "reference_first_after": asdict(after),
        "organizer_before": asdict(ratio((r.before for r in organizer), len(organizer))),
        "organizer_after": asdict(ratio((r.after for r in organizer), len(organizer))),
        "organizer_original_hits": customer_hits,
        "organizer_lost_hits": lost,
        "gains": [r.id for r in rows if r.before is False and r.after],
        "regressions": [r.id for r in rows if r.before and r.after is False],
        "changed_first": [r.id for r in rows if r.first_before != r.first_after],
        "e1b_violations": invalid,
        "warm_scoring_ms_per_query": asdict(latency(r.inference_ms for r in rows)),
        "keep": same_denominator
        and after.numerator > before.numerator
        and not lost
        and not invalid,
    }


def reordered_trace(result: Result) -> None:
    result["trace"]["top_four"] = [
        {
            "label": group["label"],
            "category_id": group["category_id"],
            "products": [trace_identity(p) for p in group["products"][:4]],
        }
        for group in result["groups"]
    ]
