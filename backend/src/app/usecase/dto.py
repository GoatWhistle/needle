from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from app.domain.inference import JsonSchema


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
    source_attributes: dict[str, list[str]] | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class LicenseOffer:
    id: int
    family_id: int
    name: str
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
class VendorRelation:
    from_family_id: int
    to_family_id: int
    kind: str
    source_url: str
    source_title: str
    source_quote: str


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
    vector: Sequence[float]


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchRecord:
    id: UUID
    session_id: UUID
    customer_id: int | None
    engine: str
    query: str
    normalized: str
    intent: JsonSchema
    shown_family_ids: list[int]
    available_count: int
    trace: JsonSchema
    synthetic: bool
    created_at: datetime
    clicked_family_id: int | None = None
    ordered: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class Recommendation:
    kind: str
    cause: str
    queries: list[str]
    search_count: int
    evidence: JsonSchema
    synonym_text: str | None = None
    family_id: int | None = None
    vendor_id: int | None = None
    category_id: int | None = None
    gap_description: str | None = None
    synthetic: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class StoredProposal(Recommendation):
    id: int
    status: str


@dataclass(frozen=True, slots=True, kw_only=True)
class ModelAnswer:
    task: str
    input_key: str
    model: str
    output: JsonSchema
    input_tokens: int | None
    output_tokens: int | None
