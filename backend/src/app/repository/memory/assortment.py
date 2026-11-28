from dataclasses import dataclass, field

from app.usecase.assortment_record import GapDecision


@dataclass(slots=True)
class MemoryAssortment:
    rows: list[GapDecision] = field(default_factory=list)

    async def latest(self, synthetic: bool, key: str | None = None) -> dict[str, GapDecision]:
        return {
            row.group_key: row
            for row in self.rows
            if row.synthetic == synthetic and (key is None or row.group_key == key)
        }

    async def lock(self, synthetic: bool, key: str) -> None:
        return None

    async def append(self, decision: GapDecision) -> None:
        self.rows.append(decision)
