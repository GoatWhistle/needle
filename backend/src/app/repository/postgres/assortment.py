from dataclasses import asdict

from psycopg import AsyncConnection
from psycopg.rows import class_row

from app.usecase.assortment_record import GapDecision

LATEST = """
SELECT DISTINCT ON (group_key)
    group_key, synthetic, outcome, basis, family_id, decided_at, queries,
    first_search_at, last_search_at, sessions, searches
FROM assortment_decision
WHERE synthetic = %s AND (%s::text IS NULL OR group_key = %s)
ORDER BY group_key, id DESC
"""

INSERT = """
INSERT INTO assortment_decision(
    group_key, synthetic, outcome, basis, family_id, decided_at, queries,
    first_search_at, last_search_at, sessions, searches
) VALUES (
    %(group_key)s, %(synthetic)s, %(outcome)s, %(basis)s, %(family_id)s, %(decided_at)s,
    %(queries)s, %(first_search_at)s, %(last_search_at)s, %(sessions)s, %(searches)s
)
"""

LOCK = "SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))"


class PostgresAssortment:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def latest(self, synthetic: bool, key: str | None = None) -> dict[str, GapDecision]:
        async with self.conn.cursor(row_factory=class_row(GapDecision)) as cur:
            await cur.execute(LATEST, (synthetic, key, key))
            return {row.group_key: row for row in await cur.fetchall()}

    async def lock(self, synthetic: bool, key: str) -> None:
        await self.conn.execute(LOCK, (f"assortment:{synthetic}:{key}",))

    async def append(self, decision: GapDecision) -> None:
        await self.conn.execute(INSERT, asdict(decision))
