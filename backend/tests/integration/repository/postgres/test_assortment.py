import asyncio
import csv
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from io import StringIO
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.controller.assortment.router import router
from app.repository.postgres.uow import PostgresUnitOfWork
from app.usecase.assortment import ReviewAssortment
from app.usecase.assortment_catalog import CatalogSuggestion, FamilyChoice
from app.usecase.dto import SearchRecord


class Catalog:
    async def check(self, query: str) -> CatalogSuggestion:
        return CatalogSuggestion("insufficient_data", "no_evidence")

    def family(self, family_id: int) -> FamilyChoice | None:
        return None

    def families(self, query: str) -> list[FamilyChoice]:
        return []


def test_saved_gap_survives_pool_reload_and_exports_csv(database_url: str) -> None:
    def new_pool() -> AsyncConnectionPool[AsyncConnection[tuple[object, ...]]]:
        return AsyncConnectionPool(database_url, min_size=1, max_size=2, open=False)

    async def save() -> None:
        async with new_pool() as pool:

            def transaction() -> PostgresUnitOfWork:
                return PostgresUnitOfWork(pool)

            async with transaction() as tx:
                for query in ("Invented Product", "invented product"):
                    await tx.journal.append(
                        SearchRecord(
                            id=uuid4(),
                            session_id=uuid4(),
                            customer_id=None,
                            engine="smart",
                            query=query,
                            normalized=query.casefold(),
                            intent={},
                            shown_family_ids=[],
                            available_count=0,
                            trace={},
                            synthetic=False,
                            created_at=datetime.now(UTC),
                        )
                    )
                await tx.commit()

            await ReviewAssortment(transaction, Catalog()).record(
                "invented product",
                synthetic=False,
                days=7,
                outcome="absent_in_feed",
                basis='Checked, "absent"',
                family_id=None,
            )

    asyncio.run(save())

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with new_pool() as pool:
            app.state.assortment = ReviewAssortment(lambda: PostgresUnitOfWork(pool), Catalog())
            yield

    app = FastAPI(lifespan=lifespan)
    app.include_router(router, prefix="/api/v1")
    with TestClient(app) as client:
        response = client.get("/api/v1/assortment-gaps/export")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    headers, gap = list(csv.reader(StringIO(response.content.decode("utf-8-sig"))))
    assert headers == [
        "Группа",
        "Примеры запросов",
        "Период",
        "Уникальные сессии",
        "Поиски",
        "Основание",
        "Решено",
    ]
    assert gap[0] == "invented product"
    assert gap[1].splitlines() == ["Invented Product", "invented product"]
    assert gap[3:6] == ["2", "2", 'Checked, "absent"']
    start, end = map(datetime.fromisoformat, gap[2].split(" / "))
    assert start <= end <= datetime.fromisoformat(gap[6])
