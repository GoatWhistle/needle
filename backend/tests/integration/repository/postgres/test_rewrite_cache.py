import asyncio

from psycopg_pool import AsyncConnectionPool

from app.repository.postgres.uow import PostgresUnitOfWork
from app.usecase.dto import ModelAnswer


def test_postgres_cache_accepts_and_returns_a_query_rewrite(database_url: str) -> None:
    async def roundtrip() -> None:
        answer = ModelAnswer(
            task="query_rewrite",
            input_key="test-rewrite",
            model="test-model",
            output={"text": "Document Studio", "scope_id": "documents", "family_id": 1},
            input_tokens=11,
            output_tokens=7,
        )
        async with AsyncConnectionPool(database_url, open=False) as pool:
            async with PostgresUnitOfWork(pool) as tx:
                await tx.cache.save(answer)
                await tx.commit()
            async with PostgresUnitOfWork(pool) as tx:
                assert await tx.cache.get(answer.task, answer.input_key, answer.model) == answer

    asyncio.run(roundtrip())
