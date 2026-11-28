from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.controller.browse_catalog import CatalogCardSchema
from app.domain.inference import JsonSchema
from app.domain.license_constraints import CapacityUnit, CheckState, PurchaseMode


class SearchInput(BaseModel):
    delivery: Literal["initial", "final"] = "final"
    query: str = Field(min_length=1, max_length=256)
    use_model: bool = True
    literal: bool = False
    session_id: UUID | None = None
    customer_id: int | None = Field(default=None, gt=0, strict=True)
    engine: Literal["smart", "baseline"] = "smart"

    @field_validator("query")
    @classmethod
    def require_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Enter search terms")
        return value


class ResultSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ProfileSchema(ResultSchema):
    id: int
    name: str
    segment: Literal["smb", "corporate", "government", "individual"]
    synthetic: bool


class CompatibilitySchema(ResultSchema):
    source_family_id: int
    source_position_id: int
    target_family_id: int
    target_position_id: int
    rule_reason: str
    matched: dict[str, list[str]]


class ConstraintCheckSchema(ResultSchema):
    field: Literal["purchase", "device", "user", "platform"]
    state: CheckState
    evidence: str | None = None
    source: Literal["feed", "title"] | None = None
    purchase: PurchaseMode | None = None


class ListedCapacitySchema(ResultSchema):
    count: int
    unit: Literal["device", "user", "node"]
    linear_price: bool


class ProductSchema(ResultSchema):
    family_id: int
    name: str
    vendor: str
    vendor_slug: str
    category_id: int
    category: str
    product_type: str
    position_id: int
    position_name: str
    attributes: dict[str, list[str]]
    price_kopecks: int
    old_price_kopecks: int
    available: bool
    url: str
    picture_url: str | None
    variant_count: int
    verdict: str
    min_price_kopecks: int | None = None
    in_stock: bool | None = None
    role: Literal["exact", "replacement", "complement", "unpriced", "requested"] | None = None
    compatibility: CompatibilitySchema | None = None
    constraint_checks: tuple[ConstraintCheckSchema, ...] = ()
    listed_capacity: ListedCapacitySchema | None = None


class SuggestionSchema(ProductSchema):
    storefront: CatalogCardSchema | None = None


class VendorFallbackSchema(ResultSchema):
    name: str
    scope: Literal["vendor", "ecosystem"]


class GroupSchema(ResultSchema):
    vendor_fallback: VendorFallbackSchema | None = None
    label: str
    category_id: int | None
    products: list[ProductSchema]
    shortfall: int


class RelationEvidenceSchema(ResultSchema):
    family_id: int
    source_url: str
    source_title: str
    source_quote: str


class BlockSchema(ResultSchema):
    kind: str
    reason: str
    products: list[ProductSchema]
    reason_code: str | None = None
    evidence: list[RelationEvidenceSchema] = []


class PurchaseConstraintSchema(ResultSchema):
    mode: PurchaseMode
    source: str | None


class CapacityConstraintSchema(ResultSchema):
    minimum: int
    unit: CapacityUnit
    source: str


class LicenseConstraintsSchema(ResultSchema):
    purchase: tuple[PurchaseConstraintSchema, ...] = ()
    capacity: tuple[CapacityConstraintSchema, ...] = ()


class IntentSchema(ResultSchema):
    normalized: str
    vendor: str | None
    family_id: int | None
    category_id: int | None
    attributes: tuple[str, ...]
    confidence: float
    platform: str | None = None
    constraints: LicenseConstraintsSchema = Field(default_factory=LicenseConstraintsSchema)


class CorrectedQuerySchema(ResultSchema):
    text: str
    kind: Literal["layout", "transliteration", "spelling"]


class AbsenceSchema(ResultSchema):
    kind: Literal["absent", "unavailable"]
    reason: str
    scope: str
    name: str | None = None


class SearchResponse(ResultSchema):
    revision: int = 1
    refinement_state: Literal["unavailable", "eligible", "pending", "retained", "accepted"] = (
        "unavailable"
    )
    absence: AbsenceSchema | None = None
    corrected_query: CorrectedQuerySchema | None
    search_id: UUID
    session_id: UUID
    query: str
    engine: str
    intent: IntentSchema
    ambiguous: bool
    first_category: int | None
    category_vendor: str | None
    groups: list[GroupSchema]
    blocks: list[BlockSchema]
    available_count: int
    trace: JsonSchema


class SearchAlternativeSchema(ResultSchema):
    kind: Literal["platform", "purchase", "capacity", "category", "example"]
    query: str
    count: int | None


class RefineInput(BaseModel):
    session_id: UUID


class RecentSearchSchema(ResultSchema):
    search_id: UUID
    query: str
    created_at: datetime
    refinement_state: str
    revision: int


class InteractionInput(BaseModel):
    revision: Literal[1, 2] | None = None
    family_id: int
    action: Literal["click", "order"]


class FailureSchema(ResultSchema):
    search_id: UUID
    query: str
    available_count: int
    clicked: bool
    created_at: datetime


class QueryCountSchema(ResultSchema):
    query: str
    count: int


class FailureClusterSchema(ResultSchema):
    key: str
    query: str
    count: int
    absent: bool
    outcome: Literal["present", "absent_in_feed", "insufficient_data"] | None = None


class ActivityMeasurementsSchema(ResultSchema):
    p50_ms: float | None
    p95_ms: float | None
    latency_measured: int
    model_searches: int
    model_measured: int
    cost_per_thousand_rub: float | None
    cost_measured: int
    absent_searches: int
    clusters: list[FailureClusterSchema]


class QueryVariantSchema(ResultSchema):
    key: str
    query: str
    count: int
    decoded: str | None = None


class IntentGroupSchema(ResultSchema):
    key: str
    query: str
    count: int
    variants: list[QueryVariantSchema]


class DailySearchesSchema(ResultSchema):
    day: date
    searches: int
    failed: int


class MetricsResponse(ResultSchema):
    measurements: ActivityMeasurementsSchema
    searches: int
    empty: int
    shortfalls: int
    shortfalls_measured: int
    failures_measured: int
    failed: int
    reformulations: int
    abandoned_failures: int
    orders: int
    sessions: int | None = None
    daily: list[DailySearchesSchema] | None = None
    popular_intents: list[IntentGroupSchema] | None = None
    failed_intents: list[IntentGroupSchema] | None = None
    top_queries: list[QueryCountSchema]
    failures: list[FailureSchema]
