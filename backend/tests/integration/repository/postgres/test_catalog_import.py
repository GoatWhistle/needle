import asyncio
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from tests.test_storage_contract import check_activity_contract, check_revision_contract

from app.repository.postgres.uow import PostgresUnitOfWork
from app.seed import import_feed

BACKEND = Path(__file__).resolve().parents[4]


async def check_catalog(url: str) -> None:
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        url, min_size=1, max_size=2, open=False
    )
    async with pool:
        await check_revision_contract(lambda: PostgresUnitOfWork(pool))
        results = await asyncio.gather(*(import_feed(BACKEND / "data", url) for _ in range(2)))
        assert sorted(results) == [False, True]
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
