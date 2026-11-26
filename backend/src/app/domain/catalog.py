from collections.abc import Callable, Sequence
from random import Random
from typing import Literal, Protocol

from app.domain.catalog_identity import catalog_key
from app.domain.normalization import normalize

type OfferKind = Literal["licence", "renewal", "support", "service", "hardware"]

_KIND_RANK: dict[OfferKind, int] = {
    "licence": 4,
    "hardware": 1,
    "renewal": 3,
    "support": 2,
    "service": 1,
}
_KIND_WORDS: dict[OfferKind, frozenset[str]] = {
    "renewal": frozenset({"продление", "обновление", "renewal", "upgrade", "upg"}),
    "support": frozenset({"техподдержка", "поддержка", "support", "maintenance"}),
    "service": frozenset({"услуга", "service"}),
}
_LICENCE_TYPES = frozenset(
    {"полный", "базовый", "подписка", "дистрибутив", "лицензия", "full", "esd"}
)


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


def offer_kind(name: str, attributes: dict[str, list[str]]) -> OfferKind:
    typed = {catalog_key(key): values for key, values in attributes.items()}
    product = {catalog_key(value) for value in typed.get("тип продукта", ())}
    if product & {"электроника", "оборудование", "hardware"}:
        return "hardware"
    licence = set(normalize(" ".join(typed.get("тип лицензии", ()))).split())
    delivery = {normalize(value) for value in typed.get("тип поставки", ())}
    if licence == {"дистрибутив"} and "физический" in delivery:
        return "hardware"
    for kind, words in _KIND_WORDS.items():
        if licence & words:
            return kind
    if licence & _LICENCE_TYPES:
        return "licence"
    title = set(normalize(name).split())
    for kind, words in _KIND_WORDS.items():
        if title & words:
            return kind
    if product & {"услуга", "услуги", "service"}:
        return "service"
    return "licence"


def representative[T: Offer](
    positions: Sequence[T],
    attributes: Sequence[str],
    *,
    identity: str = "",
    prefer_low_price: bool = False,
    preference: Callable[[T], int] | None = None,
) -> T:
    identity_words = set(normalize(identity).split())
    terms = {normalize(term) for term in attributes} - identity_words - {""}

    def priority(offer: T) -> tuple[bool, int, int, int, int, bool, int]:
        kind = offer_kind(offer.name, offer.attributes)
        facts = [offer.name, *(v for entries in offer.attributes.values() for v in entries)]
        if kind == "support":
            facts.append("техническая поддержка")
        text = f" {' '.join(normalize(fact) for fact in facts)} " if terms else ""
        return (
            available(offer),
            sum(f" {term} " in text for term in terms),
            _KIND_RANK[kind],
            preference(offer) if preference else 0,
            -offer.price if prefer_low_price else 0,
            promotion(offer),
            -offer.id,
        )

    return max(positions, key=priority)


def synthetic_signals(family_id: int) -> tuple[float, float]:
    source = Random(f"needle:{family_id}")
    return source.random(), source.random()
