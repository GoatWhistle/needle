from datetime import datetime
from uuid import UUID

from psycopg import AsyncConnection
from psycopg.rows import class_row
from psycopg.types.json import Jsonb

from app.domain.inference import JsonSchema
from app.usecase.dto import SearchRecord
from app.usecase.refinement_record import RecentSearch, RefinementClaim


class PostgresRefinements:
    conn: AsyncConnection[tuple[object, ...]]

    async def start_refinement(
        self,
        id_: UUID,
        session: UUID,
        snapshot: JsonSchema,
        ids: list[int],
        state: str,
        deadline: datetime,
    ) -> None:
        await self.conn.execute(
            """INSERT INTO search_refinement
            (search_id,session_id,initial_result,initial_ids,status,deadline_at)
            VALUES (%s,%s,%s,%s,%s,%s)""",
            (id_, session, Jsonb(snapshot), ids, state, deadline),
        )

    async def claim_refinement(
        self, id_: UUID, session: UUID, now: datetime
    ) -> RefinementClaim | None:
        cur = await self.conn.execute(
            """SELECT status,coalesce(final_result,initial_result),deadline_at
               FROM search_refinement WHERE search_id=%s AND session_id=%s FOR UPDATE""",
            (id_, session),
        )
        row = await cur.fetchone()
        if row is None:
            return None
        status, snapshot, deadline = row
        if not isinstance(snapshot, dict) or not isinstance(deadline, datetime):
            raise TypeError("Invalid stored search revision")
        if status not in ("eligible", "pending"):
            return RefinementClaim("terminal", snapshot, deadline)
        if now >= deadline:
            return RefinementClaim("expired", snapshot, deadline)
        if status == "pending":
            return RefinementClaim("pending", snapshot, deadline)
        await self.conn.execute(
            "UPDATE search_refinement SET status='pending' WHERE search_id=%s", (id_,)
        )
        return RefinementClaim("claimed", snapshot, deadline)

    async def finish_refinement(
        self, record: SearchRecord, snapshot: JsonSchema, state: str
    ) -> bool:
        cur = await self.conn.execute(
            """UPDATE search_refinement SET status=%s,final_result=%s,final_ids=%s
            WHERE search_id=%s AND status IN ('pending','eligible')
              AND (%s='retained' OR clock_timestamp()<deadline_at)""",
            (state, Jsonb(snapshot), record.shown_family_ids, record.id, state),
        )
        if cur.rowcount != 1:
            return False
        await self.conn.execute(
            """UPDATE search_log SET intent=%s, available_count=%s, trace=%s,
            shown_family_ids=ARRAY(SELECT DISTINCT unnest(shown_family_ids || %s::bigint[]))
            WHERE id=%s""",
            (
                Jsonb(record.intent),
                record.available_count,
                Jsonb(record.trace),
                record.shown_family_ids,
                record.id,
            ),
        )
        return True

    async def recent(self, offset: int, limit: int) -> list[RecentSearch]:
        async with self.conn.cursor(row_factory=class_row(RecentSearch)) as cur:
            await cur.execute(
                """SELECT s.id AS search_id, s.query,s.created_at,
                coalesce(r.status,'unavailable') AS refinement_state,
                CASE WHEN r.status='accepted' THEN 2 ELSE 1 END AS revision
                FROM search_log s LEFT JOIN search_refinement r ON s.id=r.search_id
                WHERE NOT s.synthetic ORDER BY s.created_at DESC,s.id DESC LIMIT %s OFFSET %s""",
                (limit, offset),
            )
            return await cur.fetchall()

    async def interaction_revision(
        self, id_: UUID, family_id: int, ordered: bool, revision: int
    ) -> bool:
        cur = await self.conn.execute(
            """INSERT INTO search_interaction_version(search_id,family_id,ordered,revision)
            SELECT s.id,%s,%s,%s FROM search_log s LEFT JOIN search_refinement r ON s.id=r.search_id
            WHERE s.id=%s AND CASE WHEN %s=1 THEN %s=ANY(coalesce(r.initial_ids,s.shown_family_ids))
                ELSE r.status='accepted' AND %s=ANY(r.final_ids) END""",
            (family_id, ordered, revision, id_, revision, family_id, family_id),
        )
        return cur.rowcount == 1
