from collections.abc import Sequence

from psycopg import AsyncConnection
from psycopg.rows import class_row, scalar_row
from psycopg.types.json import Jsonb

from app.usecase.dto import Position
from app.usecase.interface.enrichment import Enrichment

RAW_POSITIONS = """
SELECT id, family_id, name, url, description, price, old_price, available, picture_url, attributes
FROM position WHERE family_id = ANY(%s) ORDER BY family_id, id
"""


OFFERS_BY_ID = """
SELECT id, family_id, name, url, description, price, old_price, available, picture_url, attributes
FROM position WHERE id = ANY(%s)
"""


class PostgresEnrichment:
    def __init__(self, conn: AsyncConnection[tuple[object, ...]]) -> None:
        self.conn = conn

    async def raw_offers(self, ids: Sequence[int]) -> list[Position]:
        async with self.conn.cursor(row_factory=class_row(Position)) as cur:
            await cur.execute(OFFERS_BY_ID, (list(ids),))
            return await cur.fetchall()

    async def raw_positions(self, ids: Sequence[int]) -> list[Position]:
        async with self.conn.cursor(row_factory=class_row(Position)) as cur:
            await cur.execute(RAW_POSITIONS, (list(ids),))
            return await cur.fetchall()

    async def completed(self) -> set[int]:
        async with self.conn.cursor(row_factory=scalar_row) as cur:
            await cur.execute("SELECT id FROM family WHERE enriched_by IS NOT NULL")
            return {i for i in await cur.fetchall() if isinstance(i, int)}

    async def rows(self) -> list[Enrichment]:
        async with self.conn.cursor(row_factory=class_row(Enrichment)) as cur:
            await cur.execute("""
                SELECT id AS family_id, enrichment_source AS source_position, enriched_by, purpose,
                       attributes, enrichment_synonyms AS synonyms, offer_compatibility AS offers
                FROM family WHERE enriched_by IS NOT NULL ORDER BY id""")
            return [
                Enrichment(
                    r.family_id,
                    r.source_position,
                    r.enriched_by,
                    r.purpose,
                    tuple(r.attributes),
                    tuple(r.synonyms),
                    {int(k): v for k, v in r.offers.items()},
                )
                async for r in cur
            ]

    async def save(self, rows: Sequence[Enrichment]) -> None:
        async with self.conn.cursor() as cur:
            await cur.executemany(
                """
                UPDATE family SET enrichment_source=%s, enriched_by=%s, purpose=%s, attributes=%s,
                    enrichment_synonyms=%s, offer_compatibility=%s
                WHERE id=%s AND enriched_by IS NULL""",
                [
                    (
                        r.source_position,
                        r.enriched_by,
                        r.purpose,
                        Jsonb(r.attributes),
                        list(r.synonyms),
                        Jsonb(r.offers),
                        r.family_id,
                    )
                    for r in rows
                ],
            )

    async def publish_aliases(self, aliases: dict[str, tuple[str, int]]) -> None:
        async with self.conn.cursor() as cur:
            await cur.executemany(
                """
                INSERT INTO synonym(text, normalized, family_id, origin) VALUES (%s,%s,%s,'enrichment')
                ON CONFLICT (normalized) DO NOTHING""",
                [(text, key, target) for key, (text, target) in aliases.items()],
            )
