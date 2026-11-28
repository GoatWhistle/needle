import argparse
import asyncio
import json
import os
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.adapter.embeddings.snapshot import MODEL, REVISION, checksum, iter_snapshot
from app.adapter.enrichment.snapshot import FILENAME, read_snapshot
from app.adapter.feed.yml import CatalogFeed
from app.domain.offer_compatibility import explicit_compatibility
from app.repository.postgres.uow import PostgresUnitOfWork
from app.usecase.dto import UpsellRule, VendorRelation
from app.usecase.import_catalog import ImportCatalog
from app.usecase.import_embeddings import ImportEmbeddings
from app.usecase.import_enrichment import ImportEnrichment


async def import_feed(data: Path, database_url: str) -> bool:
    path = data / "feed" / "catalog.xml.gz"
    checksum = (path.parent / "SHA256SUMS").read_text().split()[0]
    rules = [UpsellRule(**r) for r in json.loads((data / "upsell_rules.json").read_text())]
    relations = [
        VendorRelation(**r) for r in json.loads((data / "vendor_relations.json").read_text())
    ]
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        database_url, min_size=1, max_size=1, open=False
    )
    async with pool:
        usecase = ImportCatalog(lambda: PostgresUnitOfWork(pool), CatalogFeed(path))
        return await usecase.execute(expected_digest=checksum, rules=rules, relations=relations)


async def install_vectors(data: Path, database_url: str) -> bool:
    directory = data / "embeddings"
    feed = data / "feed" / "catalog.xml.gz"
    digest = checksum(directory / "manifest.json")
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        database_url, min_size=1, max_size=1, open=False
    )
    async with pool:
        installer = ImportEmbeddings(lambda: PostgresUnitOfWork(pool))
        return await installer.execute(
            digest=digest,
            model=f"{MODEL}@{REVISION}",
            dimensions=1024,
            read=lambda: iter_snapshot(directory, feed),
        )


async def install_enrichment(data: Path, database_url: str) -> bool:
    catalog_digest = checksum(data / "feed" / "catalog.xml.gz")
    digest, rows = read_snapshot(data / "enrichment" / FILENAME, catalog_digest)
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        database_url, min_size=1, max_size=1, open=False
    )
    async with pool:
        return await ImportEnrichment(
            lambda: PostgresUnitOfWork(pool), explicit_compatibility
        ).execute(rows, digest, catalog_digest)


async def seed(data: Path, url: str, component: str) -> None:
    if component in ("all", "catalog"):
        installed = await import_feed(data, url)
        print("Catalog imported" if installed else "Catalog already installed", flush=True)
    if component in ("all", "enrichment"):
        installed = await install_enrichment(data, url)
        print("Enrichment imported" if installed else "Enrichment already installed", flush=True)
    if component in ("all", "embeddings"):
        installed = await install_vectors(data, url)
        print("Embeddings imported" if installed else "Embeddings already installed", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "component",
        nargs="?",
        choices=("all", "catalog", "embeddings", "enrichment"),
        default="all",
    )
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[2] / "data")
    args = parser.parse_args()
    if not (url := os.environ.get("DATABASE_URL")):
        parser.error("DATABASE_URL must point to the migrated PostgreSQL database")
    asyncio.run(seed(args.data, url, args.component))


if __name__ == "__main__":
    main()
