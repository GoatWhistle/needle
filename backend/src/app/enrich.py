import argparse
import asyncio
import os
from contextlib import AsyncExitStack
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.adapter.embeddings.snapshot import checksum
from app.adapter.enrichment.snapshot import FILENAME, write_snapshot
from app.adapter.llm.openai_compatible import OpenAICompatibleModel
from app.domain.offer_compatibility import explicit_compatibility
from app.main import build_language_model
from app.repository.postgres.uow import PostgresUnitOfWork
from app.settings import Settings, load_settings
from app.task_runtime import build_tasks
from app.usecase.enrich_families import EnrichFamilies


async def export(data: Path, settings: Settings, batch_size: int, concurrency: int) -> int:
    if not settings.database_url:
        raise ValueError("DATABASE_URL must point to the migrated and seeded catalog")
    digest = checksum(data / "feed" / "catalog.xml.gz")
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        settings.database_url, min_size=1, max_size=concurrency, open=False
    )
    async with pool, AsyncExitStack() as resources:

        def transaction() -> PostgresUnitOfWork:
            return PostgresUnitOfWork(pool)

        async with transaction() as tx:
            if await tx.catalog.reserve("catalog", digest):
                raise ValueError("Seed catalog before enriching families")
        language = build_language_model(settings)
        if isinstance(language, OpenAICompatibleModel):
            resources.push_async_callback(language.aclose)
        tasks = build_tasks(
            language,
            transaction,
            settings.language_timeout_s,
            settings.language_cache_only,
        )
        count = await EnrichFamilies(
            transaction, explicit_compatibility, tasks.enrichment if tasks else None
        ).execute(batch_size, concurrency)
        async with transaction() as tx:
            rows = await tx.enrichment.rows()
            if {r.family_id for r in rows} != await tx.catalog.family_ids():
                raise ValueError("Enrichment snapshot is incomplete")
        write_snapshot(data / "enrichment" / FILENAME, rows, digest)
        return count


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[2] / "data")
    parser.add_argument("--batch-size", type=int, default=16, choices=range(10, 21))
    parser.add_argument("--concurrency", type=int, default=2)
    args = parser.parse_args()
    if args.concurrency < 1:
        parser.error("concurrency must be positive")
    count = asyncio.run(
        export(args.data, load_settings(os.environ), args.batch_size, args.concurrency)
    )
    print(f"Processed {count} new families; snapshot exported")


if __name__ == "__main__":
    main()
