from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from app.domain.catalog_identity import catalog_key
from app.domain.inference import JsonSchema
from app.domain.license_constraints import ConstraintCheck
from app.domain.listed_capacity import ListedCapacity
from app.domain.search import CorrectedQuery, Intent, VendorFallback
from app.usecase.activity_groups import DailySearches, IntentGroup
from app.usecase.activity_measurements import ActivityMeasurements
from app.usecase.category_evidence import SearchAbsence
from app.usecase.dto import SearchRecord

type RefinementState = Literal["unavailable", "eligible", "pending", "retained", "accepted"]

type FillRole = Literal["exact", "replacement", "complement", "unpriced", "requested"]


@dataclass(frozen=True, slots=True, kw_only=True)
class CompatibilityProof:
    source_family_id: int
    source_position_id: int
    target_family_id: int
    target_position_id: int
    rule_reason: str
    matched: dict[str, list[str]]


@dataclass(frozen=True, slots=True, kw_only=True)
class Product:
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
    role: FillRole | None = None
    compatibility: CompatibilityProof | None = None
    constraint_checks: tuple[ConstraintCheck, ...] = ()
    listed_capacity: ListedCapacity | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Group:
    label: str
    category_id: int | None
    products: list[Product]
    shortfall: int
    vendor_fallback: VendorFallback | None = None
    license_checked: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationEvidence:
    family_id: int
    source_url: str
    source_title: str
    source_quote: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Block:
    kind: str
    reason: str
    products: list[Product]
    reason_code: str | None = None
    evidence: tuple[RelationEvidence, ...] = ()


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchResult:
    search_id: UUID
    session_id: UUID
    query: str
    engine: str
    intent: Intent
    ambiguous: bool
    first_category: int | None
    category_vendor: str | None
    groups: list[Group]
    blocks: list[Block]
    available_count: int
    trace: JsonSchema
    corrected_query: CorrectedQuery | None = None
    absence: SearchAbsence | None = None
    refinement_state: RefinementState = "unavailable"
    revision: int = 1

    def record(self, created_at: datetime, *, synthetic: bool) -> SearchRecord:
        shown = dict.fromkeys(p.family_id for g in self.groups for p in g.products)
        shown.update((p.family_id, None) for block in self.blocks for p in block.products)
        return SearchRecord(
            id=self.search_id,
            session_id=self.session_id,
            customer_id=self.trace.get("customer_id"),
            engine=self.engine,
            query=self.query,
            normalized=catalog_key(self.query) if self.intent.constraints.explicit else self.intent.normalized,
            intent=asdict(self.intent),
            shown_family_ids=list(shown),
            available_count=self.available_count,
            trace=self.trace,
            synthetic=synthetic,
            created_at=created_at,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class FailedSearch:
    search_id: UUID
    query: str
    available_count: int
    clicked: bool
    created_at: datetime


@dataclass(frozen=True, slots=True)
class QueryCount:
    query: str
    count: int


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchMetrics:
    measurements: ActivityMeasurements
    searches: int
    empty: int
    shortfalls: int
    shortfalls_measured: int
    failures_measured: int
    failed: int
    reformulations: int
    abandoned_failures: int
    orders: int
    top_queries: list[QueryCount]
    failures: list[FailedSearch]
    sessions: int
    daily: list[DailySearches]
    popular_intents: list[IntentGroup]
    failed_intents: list[IntentGroup]
