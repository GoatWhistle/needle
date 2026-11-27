import asyncio
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from tests.test_storage_contract import check_activity_contract, check_revision_contract

from app.repository.postgres.uow import PostgresUnitOfWork
from app.seed import import_feed, install_enrichment

BACKEND = Path(__file__).resolve().parents[4]


async def check_catalog(url: str) -> None:
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        url, min_size=1, max_size=2, open=False
    )
    async with pool:
        await check_revision_contract(lambda: PostgresUnitOfWork(pool))
        results = await asyncio.gather(*(import_feed(BACKEND / "data", url) for _ in range(2)))
        assert sorted(results) == [False, True]
        installed = await asyncio.gather(
            *(install_enrichment(BACKEND / "data", url) for _ in range(2))
        )
        assert sorted(installed) == [False, True]
        async with pool.connection() as conn:
            cursor = await conn.execute("""
                SELECT count(*), count(*) FILTER (WHERE f.enriched_by = 'feed-extractive-v1'),
                       count(*) FILTER (WHERE f.id = source.family_id)
                FROM family f LEFT JOIN position source ON source.id = f.enrichment_source
            """)
            coverage = await cursor.fetchone()
            assert coverage is not None and isinstance(coverage[0], int) and coverage[0] > 0
            assert coverage[0] == coverage[1] == coverage[2]
            cursor = await conn.execute("""
                SELECT count(*), count(p.id), count(*) FILTER (WHERE f.id = p.family_id)
                FROM family f CROSS JOIN LATERAL jsonb_object_keys(f.offer_compatibility) AS offer(id)
                LEFT JOIN position p ON p.id = offer.id::integer
            """)
            evidence = await cursor.fetchone()
            assert evidence is not None and isinstance(evidence[0], int) and evidence[0] > 0
            assert evidence[0] == evidence[1] == evidence[2]
        await check_activity_contract(lambda: PostgresUnitOfWork(pool), 121231)
        async with pool.connection() as conn:
            cur = await conn.execute("""
                SELECT (SELECT count(*) FROM position),
                       (SELECT count(*) FROM family WHERE product_type = 'software'),
                       (SELECT count(*) FROM customer WHERE synthetic),
                       (SELECT count(*) FROM upsell_rule),
                       (SELECT count(*) FROM synonym WHERE origin = 'catalog')
            """)
            row = await cur.fetchone()
            assert row is not None and row[:4] == (136040, 4413, 16, 10)
            assert isinstance(row[4], int) and row[4] > 0


def test_full_feed_is_atomic_across_concurrent_seeders(database_url: str) -> None:
    asyncio.run(check_catalog(database_url))
