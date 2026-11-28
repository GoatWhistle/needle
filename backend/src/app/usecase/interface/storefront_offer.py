from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class StorefrontOffer:
    family_id: int
    price_kopecks: int
    available: bool
    picture_url: str | None
    url: str
    price_varies: bool = field(default=False, kw_only=True)
