import asyncio
import subprocess
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool
from tests.test_storage_contract import check_activity_contract, check_revision_contract

from app.repository.postgres.uow import PostgresUnitOfWork
from app.seed import import_feed

BACKEND = Path(__file__).resolve().parents[4]


def docker(*args: str) -> str:
    return subprocess.run(
        ["docker", *args], check=True, text=True, capture_output=True, timeout=180
    ).stdout.strip()


@pytest.fixture(scope="module")
def database_url() -> Iterator[str]:
    name = f"needle-catalog-test-{uuid4().hex}"
    docker(
        "run",
        "-d",
        "--name",
        name,
        "-p",
        "127.0.0.1::5432",
        "-e",
        "POSTGRES_PASSWORD=test",
        "postgres:16-alpine",
    )
    try:
        docker(
            "run",
            "--rm",
            "--network",
            f"container:{name}",
            "-v",
            f"{BACKEND}/migrations/postgres:/db/migrations:ro",
            "-e",
            "DATABASE_URL=postgres://postgres:test@127.0.0.1:5432/postgres?sslmode=disable",
            "-e",
            "DBMATE_NO_DUMP_SCHEMA=true",
            "ghcr.io/amacneil/dbmate:2.36.0",
            "--wait",
            "up",
        )
        port = docker("port", name, "5432/tcp").split(":")[-1]
        yield f"postgresql://postgres:test@127.0.0.1:{port}/postgres"
    finally:
        docker("rm", "-f", "-v", name)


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
