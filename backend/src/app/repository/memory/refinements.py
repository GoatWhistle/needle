from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from uuid import UUID

from app.domain.inference import JsonSchema
from app.usecase.dto import SearchRecord
from app.usecase.refinement_record import RecentSearch, RefinementClaim


@dataclass(slots=True)
class MemoryRevision:
    session: UUID
    initial: JsonSchema
    initial_ids: list[int]
    status: str
    deadline: datetime
    final: JsonSchema | None = None
    final_ids: list[int] = field(default_factory=list)


@dataclass(slots=True)
class MemoryRefinements:
    records: dict[UUID, SearchRecord] = field(default_factory=dict)
    revisions: dict[UUID, MemoryRevision] = field(default_factory=dict)
    interactions: list[tuple[UUID, int, bool, int]] = field(default_factory=list)

    async def start_refinement(
        self,
        id_: UUID,
        session: UUID,
        snapshot: JsonSchema,
        ids: list[int],
        state: str,
        deadline: datetime,
    ) -> None:
        self.revisions[id_] = MemoryRevision(session, snapshot, ids, state, deadline)

    async def claim_refinement(
        self, id_: UUID, session: UUID, now: datetime
    ) -> RefinementClaim | None:
        row = self.revisions.get(id_)
        if row is None or row.session != session:
            return None
        if row.status not in ("eligible", "pending"):
            return RefinementClaim("terminal", row.final or row.initial, row.deadline)
        if row.deadline <= now:
            return RefinementClaim("expired", row.initial, row.deadline)
        if row.status == "pending":
            return RefinementClaim("pending", row.initial, row.deadline)
        row.status = "pending"
        return RefinementClaim("claimed", row.initial, row.deadline)

    async def finish_refinement(
        self, record: SearchRecord, snapshot: JsonSchema, state: str
    ) -> bool:
        row = self.revisions[record.id]
        if row.status not in ("pending", "eligible") or (
            state != "retained" and datetime.now(UTC) >= row.deadline
        ):
            return False
        row.status, row.final, row.final_ids = state, snapshot, record.shown_family_ids
        prior = self.records[record.id]
        self.records[record.id] = replace(
            prior,
            intent=record.intent,
            trace=record.trace,
            available_count=record.available_count,
            shown_family_ids=list(dict.fromkeys(row.initial_ids + row.final_ids)),
        )
        return True

    async def recent(self, offset: int, limit: int) -> list[RecentSearch]:
        rows = sorted(
            (r for r in self.records.values() if not r.synthetic),
            key=lambda r: (r.created_at, r.id),
            reverse=True,
        )
        result = []
        for r in rows[offset : offset + limit]:
            rev = self.revisions.get(r.id)
            status = rev.status if rev else "unavailable"
            result.append(
                RecentSearch(r.id, r.query, r.created_at, status, 2 if status == "accepted" else 1)
            )
        return result

    async def interaction_revision(
        self, id_: UUID, family_id: int, ordered: bool, revision: int
    ) -> bool:
        row = self.revisions.get(id_)
        if row:
            allowed = (
                row.initial_ids
                if revision == 1
                else row.final_ids
                if row.status == "accepted"
                else []
            )
        else:
            record = self.records.get(id_)
            allowed = record.shown_family_ids if record and revision == 1 else []
        if family_id not in allowed:
            return False
        self.interactions.append((id_, family_id, ordered, revision))
        return True
