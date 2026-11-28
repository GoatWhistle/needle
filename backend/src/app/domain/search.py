from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

from app.domain.category_scope import CategoryScope, ScopeMatch
from app.domain.jargon import JargonDictionary
from app.domain.license_constraints import LicenseConstraints

type ProductTask = Literal[
    "cad",
    "office",
    "remote",
    "meetings",
    "photos",
    "network_scan",
    "backup",
    "signature",
    "endpoint",
]

type TargetKind = Literal["family", "category", "vendor"]


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchFamily:
    id: int
    name: str
    vendor: str
    vendor_name: str
    category_id: int
    category: str
    product_type: str
    description: str
    variant_count: int
    available_count: int
    popularity: float
    margin: float
    attributes: Sequence[str] = ()
    server_edition: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchCategory:
    id: int
    name: str
    parent_id: int | None


@dataclass(frozen=True, slots=True, kw_only=True)
class Term:
    normalized: str
    kind: TargetKind
    target: str
    surface: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class Hit:
    kind: Literal["family", "category"]
    id: int
    score: float
    semantic: float | None = None
    lexical: float | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrectedQuery:
    text: str
    kind: Literal["layout", "transliteration", "spelling"]


@dataclass(frozen=True, slots=True, kw_only=True)
class CorrectionDecision:
    original: str
    proposed: str
    kind: Literal["layout", "transliteration", "spelling"]
    accepted: bool
    reason: str


@dataclass(frozen=True, slots=True, kw_only=True)
class Intent:
    scopes: tuple[ScopeMatch, ...] = ()
    correction_decisions: tuple[CorrectionDecision, ...] = ()
    normalized: str
    task: ProductTask | None = None
    explicit_replacement: bool = False
    vendor: str | None = None
    family_id: int | None = None
    category_id: int | None = None
    attributes: tuple[str, ...] = ()
    confidence: float = 0.0
    corrected_query: CorrectedQuery | None = None
    dictionary_form: str | None = None
    platform: str | None = None
    constraints: LicenseConstraints = field(default_factory=LicenseConstraints)


@dataclass(frozen=True, slots=True, kw_only=True)
class RankedFamily:
    id: int
    verdict: Literal["exact", "substitute", "alternative"]
    score: float


@dataclass(frozen=True, slots=True, kw_only=True)
class VendorFallback:
    name: str
    scope: Literal["vendor", "ecosystem"]


@dataclass(frozen=True, slots=True, kw_only=True)
class ResultGroup:
    label: str
    families: tuple[RankedFamily, ...]
    category_id: int | None = None
    shortfall: int = 0
    vendor_fallback: VendorFallback | None = None
    candidates: tuple[RankedFamily, ...] = ()
    named_vendor: str | None = None
    unpriced: tuple[RankedFamily, ...] = ()
    fill_same_supplier: bool = False
    prefer_three: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class PlannedResults:
    groups: tuple[ResultGroup, ...]
    purpose_scoped: bool = False
    requested_family_id: int | None = None
    explicit_replacement: bool = False
    ambiguous: bool = False
    first_category: int | None = None
    category_vendor: str | None = None


@dataclass(frozen=True, slots=True)
class SearchCatalog:
    families: dict[int, SearchFamily]
    categories: dict[int, SearchCategory]
    terms: dict[str, Term] = field(default_factory=dict)
    scopes: tuple[CategoryScope, ...] = ()
    jargon: JargonDictionary = field(default_factory=JargonDictionary)
