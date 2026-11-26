from collections.abc import Sequence

from app.repository.memory.state import MemoryState
from app.usecase.dto import Position, Synonym
from app.usecase.interface.enrichment import Enrichment


class MemoryEnrichment:
    def __init__(self, state: MemoryState) -> None:
        self.state = state

    async def completed(self) -> set[int]:
        return set(self.state.enrichments)

    async def rows(self) -> list[Enrichment]:
        return sorted(self.state.enrichments.values(), key=lambda r: r.family_id)

    async def raw_offers(self, ids: Sequence[int]) -> list[Position]:
        positions = self.state.catalog.positions
        return [positions[i] for i in ids if i in positions]

    async def raw_positions(self, ids: Sequence[int]) -> list[Position]:
        wanted = set(ids)
        return [p for p in self.state.catalog.positions.values() if p.family_id in wanted]

    async def save(self, rows: Sequence[Enrichment]) -> None:
        for r in rows:
            self.state.enrichments.setdefault(r.family_id, r)

    async def publish_aliases(self, aliases: dict[str, tuple[str, int]]) -> None:
        for key, (text, target) in aliases.items():
            self.state.lexicon.terms.setdefault(
                key, Synonym(text=text, normalized=key, family=target)
            )
