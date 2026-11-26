from collections.abc import Callable, Sequence
from random import Random
from typing import Protocol

from app.domain.catalog_identity import catalog_key


class Offer(Protocol):
    @property
    def id(self) -> int: ...
    @property
    def name(self) -> str: ...
    @property
    def attributes(self) -> dict[str, list[str]]: ...
    @property
    def available(self) -> bool: ...
    @property
    def price(self) -> int: ...
    @property
    def old_price(self) -> int: ...


def available(offer: Offer) -> bool:
    return offer.available and offer.price > 0


def promotion(offer: Offer) -> bool:
    return available(offer) and offer.old_price > offer.price


def attribute_matches(name: str, facts: dict[str, list[str]], attributes: Sequence[str]) -> int:
    if not attributes:
        return 0
    values = [name, *(v for entries in facts.values() for v in entries)]
    text = catalog_key(" ".join(values))
    return sum(catalog_key(attr) in text for attr in attributes if attr)


def representative[T: Offer](
    positions: Sequence[T],
    attributes: Sequence[str],
    *,
    sale: bool = False,
    preference: Callable[[T], int] | None = None,
) -> T:
    def priority(offer: T) -> tuple[bool, bool, int, int, int]:
        return (
            available(offer),
            sale and promotion(offer),
            attribute_matches(offer.name, offer.attributes, attributes),
            preference(offer) if preference else 0,
            -offer.id,
        )

    return max(positions, key=priority)


def synthetic_signals(family_id: int) -> tuple[float, float]:
    source = Random(f"needle:{family_id}")
    return source.random(), source.random()
