import asyncio
import json
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from tests.test_storage_contract import check_activity_contract, check_revision_contract

from app.repository.postgres.uow import PostgresUnitOfWork
from app.seed import import_feed, install_enrichment

BACKEND = Path(__file__).resolve().parents[4]
DATA = BACKEND / "data"


async def check_catalog(url: str, initial_data: Path) -> None:
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        url, min_size=1, max_size=2, open=False
    )
    async with pool:
        await check_revision_contract(lambda: PostgresUnitOfWork(pool))
        results = await asyncio.gather(*(import_feed(initial_data, url) for _ in range(2)))
        assert sorted(results) == [False, True]
        upgrades = await asyncio.gather(*(import_feed(DATA, url) for _ in range(2)))
        assert upgrades == [False, False]
        installed = await asyncio.gather(*(install_enrichment(DATA, url) for _ in range(2)))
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
            assert row is not None and row[:4] == (136040, 4413, 16, 31)
            assert isinstance(row[4], int) and row[4] > 0
            counts = await conn.execute(
                "SELECT origin, count(*) FROM upsell_rule GROUP BY origin ORDER BY origin"
            )
            assert await counts.fetchall() == [("briefing", 4), ("model", 21), ("team", 6)]
            relations = await conn.execute(
                "SELECT count(*) FROM relation WHERE kind = 'compatible' AND source_title <> ''"
            )
            assert await relations.fetchone() == (6,)


def test_full_feed_is_atomic_across_concurrent_seeders(database_url: str, tmp_path: Path) -> None:
    baseline = json.loads((DATA / "upsell" / "candidates-v1.json").read_bytes())["existing_rules"]
    (tmp_path / "feed").symlink_to(DATA / "feed", target_is_directory=True)
    (tmp_path / "upsell_rules.json").write_text(json.dumps(baseline))
    (tmp_path / "vendor_relations.json").write_text("[]")
    asyncio.run(check_catalog(database_url, tmp_path))
