from dataclasses import dataclass

from app.domain.jargon import ProductLine


@dataclass(frozen=True, slots=True)
class Capability:
    family_id: int
    role: str
    source_url: str
    excerpt: str
    domestic: bool = False


@dataclass(frozen=True, slots=True)
class CategoryScope:
    id: str
    aliases: tuple[str, ...]
    category_ids: tuple[int, ...]
    include_descendants: bool
    capabilities: tuple[Capability, ...]


@dataclass(frozen=True, slots=True)
class ScopeMatch:
    id: str
    role: str | None
    source_family_id: int | None
    origin_filter: str | None
    evidence: str
    vendor: str | None = None
    missing_name: str | None = None
    line: ProductLine | None = None
