from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.usecase.dto import Position


@dataclass(frozen=True, slots=True)
class Enrichment:
    family_id: int
    source_position: int
    enriched_by: str
    purpose: str
    attributes: tuple[str, ...]
    synonyms: tuple[str, ...]
    offers: dict[int, dict[str, list[str]]]


class EnrichmentRepository(Protocol):
    async def completed(self) -> set[int]: ...
    async def rows(self) -> list[Enrichment]: ...
    async def raw_offers(self, ids: Sequence[int]) -> list[Position]: ...
    async def raw_positions(self, ids: Sequence[int]) -> list[Position]: ...
    async def save(self, rows: Sequence[Enrichment]) -> None: ...
    async def publish_aliases(self, aliases: dict[str, tuple[str, int]]) -> None: ...
