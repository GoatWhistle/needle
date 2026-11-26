import argparse
import asyncio
import json
import os
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.adapter.feed.yml import CatalogFeed
from app.repository.postgres.uow import PostgresUnitOfWork
from app.usecase.dto import UpsellRule
from app.usecase.import_catalog import ImportCatalog


async def import_feed(data: Path, database_url: str) -> bool:
    path = data / "feed" / "catalog.xml.gz"
    checksum = (path.parent / "SHA256SUMS").read_text().split()[0]
    rules = [UpsellRule(**r) for r in json.loads((data / "upsell_rules.json").read_text())]
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        database_url, min_size=1, max_size=1, open=False
    )
    async with pool:
        usecase = ImportCatalog(lambda: PostgresUnitOfWork(pool), CatalogFeed(path))
        return await usecase.execute(expected_digest=checksum, rules=rules)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[2] / "data")
    args = parser.parse_args()
    if not (url := os.environ.get("DATABASE_URL")):
        parser.error("DATABASE_URL must point to the migrated PostgreSQL database")
    installed = asyncio.run(import_feed(args.data, url))
    print("Catalog imported" if installed else "Catalog already installed")


if __name__ == "__main__":
    main()
