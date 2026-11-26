import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg import AsyncConnection, connect
from psycopg_pool import AsyncConnectionPool

from app.controller.family_variants import router
from app.repository.postgres.uow import PostgresUnitOfWork
from app.seed import import_feed
from app.usecase.family_variants import FamilyVariants


def test_astra_http_pages_match_the_source_positions(database_url: str) -> None:
    data = Path(__file__).resolve().parents[4] / "data"
    asyncio.run(import_feed(data, database_url))

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
            database_url, open=False
        )
        async with pool:
            app.state.family_variants = FamilyVariants(lambda: PostgresUnitOfWork(pool))
            yield

    app = FastAPI(lifespan=lifespan)
    app.include_router(router, prefix="/api/v1")
    with TestClient(app) as client, connect(database_url) as conn:
        first = client.get("/api/v1/families/121231/positions")
        assert first.status_code == 200
        all_rows = first.json()
        total = conn.execute("SELECT count(*) FROM position WHERE family_id=121231").fetchone()
        assert total == (all_rows["total"],)
        assert len(all_rows["positions"]) == 20
        key, value = "Версия", "Воронеж"
        expected = conn.execute(
            """
          SELECT id,name,price,url FROM position WHERE family_id=121231
          AND (attributes->%s) ? %s ORDER BY (price <= 0), price, id""",
            (key, value),
        ).fetchall()
        assert len(expected) > 21
        params: dict[str, str | int] = {"attribute": key, "value": value, "offset": 20, "limit": 1}
        page = client.get("/api/v1/families/121231/positions", params=params).json()
        assert page["total"] == len(expected) and page["facets"] == all_rows["facets"]
        row = page["positions"][0]
        id_, name, price, url = expected[20]
        assert (row["id"], row["name"], row["url"], row["price"]) == (id_, name, url, price / 100)
        assert value in row["attributes"][key].split(", ")
        assert (
            client.get("/api/v1/families/121231/positions", params={"attribute": key}).status_code
            == 422
        )
        assert client.get("/api/v1/families/0/positions").status_code == 404
