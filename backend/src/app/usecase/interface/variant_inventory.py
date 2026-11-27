from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class VariantOffer:
    id: int
    name: str
    price: int
    url: str
    attributes: dict[str, list[str]]
