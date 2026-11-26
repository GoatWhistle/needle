from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StorefrontOffer:
    family_id: int
    price_kopecks: int
    available: bool
    picture_url: str | None
    url: str
