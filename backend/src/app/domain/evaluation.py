from collections.abc import Iterable
from dataclasses import dataclass
from math import ceil
from statistics import median
from typing import Literal

ReferenceKind = Literal["family", "vendor", "category", "missing", "ambiguous"]


@dataclass(frozen=True, slots=True)
class Reference:
    kind: ReferenceKind
    family_ids: frozenset[int]
    category_id: int | None
    vendor_slug: str | None


@dataclass(frozen=True, slots=True)
class Card:
    family_id: int | None
    available: bool | None
    category_id: int | None = None
    vendor_slug: str | None = None


def reference_first(
    reference: Reference,
    cards: tuple[Card, ...],
    *,
    first_category: int | None = None,
    category_vendor: str | None = None,
) -> bool | None:
    if reference.kind in {"ambiguous", "missing"}:
        return None
    if first_category is not None:
        return (
            reference.kind == "category"
            and first_category == reference.category_id
            and category_vendor == reference.vendor_slug
        )
    if not cards:
        return False
    first = cards[0]
    if first.family_id is None:
        return None
    if reference.kind == "category" and first.category_id is not None:
        return (
            first.category_id == reference.category_id
            and first.vendor_slug == reference.vendor_slug
        )
    return first.family_id in reference.family_ids


def precision_at_4(cards: tuple[Card, ...], acceptable: frozenset[int]) -> int | None:
    top = cards[:4]
    if not acceptable or any(card.family_id is None for card in top):
        return None
    return len(acceptable.intersection(card.family_id for card in top))


def available_families(cards: tuple[Card, ...]) -> int:
    return len({card.family_id for card in cards if card.available and card.family_id is not None})


def four_available(cards: tuple[Card, ...]) -> bool | None:
    known_count = available_families(cards)
    if known_count >= 4:
        return True
    if any(card.family_id is None or card.available is None for card in cards):
        return None
    return False


def clarification_matches(expected: frozenset[int], offered: Iterable[int | None]) -> bool:
    return expected == frozenset(offered)


@dataclass(frozen=True, slots=True)
class Ratio:
    numerator: int
    denominator: int
    eligible: int
    value: float | None


def ratio(values: Iterable[int | None], eligible: int, *, slots: int = 1) -> Ratio:
    known = [value for value in values if value is not None]
    denominator = len(known) * slots
    numerator = sum(known)
    return Ratio(numerator, denominator, eligible, numerator / denominator if denominator else None)


@dataclass(frozen=True, slots=True)
class Latency:
    median: float | None
    p95: float | None
    sample_size: int


def latency(values: Iterable[float | None]) -> Latency:
    known = sorted(value for value in values if value is not None)
    if not known:
        return Latency(None, None, 0)
    return Latency(median(known), known[ceil(len(known) * 0.95) - 1], len(known))
