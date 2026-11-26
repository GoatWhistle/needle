from dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class Vendor:
    slug: str
    name: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Category:
    id: int
    name: str
    parent_id: int | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Family:
    id: int
    name: str
    vendor: str
    category_id: int
    product_type: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Position:
    id: int
    family_id: int
    name: str
    url: str
    description: str
    price: int
    old_price: int
    available: bool
    picture_url: str | None
    attributes: dict[str, list[str]]


@dataclass(frozen=True, slots=True, kw_only=True)
class Catalog:
    vendors: tuple[Vendor, ...]
    categories: tuple[Category, ...]
    families: tuple[Family, ...]
    hardware_families: dict[int, int]


@dataclass(frozen=True, slots=True, kw_only=True)
class Synonym:
    text: str
    normalized: str
    vendor: str | None = None
    family: int | None = None
    category: int | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class UpsellRule:
    category_id: int
    needed_category_id: int
    reason: str
    origin: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Customer:
    id: int
    name: str
    segment: str
    purchases: tuple[int, ...]
    synthetic: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class VectorRecord:
    family_id: int | None
    category_id: int | None
    model: str
    vector: list[float]
