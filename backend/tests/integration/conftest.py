import asyncio
import subprocess
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest

from app.seed import import_feed, install_enrichment, install_vectors

BACKEND = Path(__file__).resolve().parents[2]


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


@pytest.fixture(scope="module")
def search_database_url(database_url: str) -> str:
    asyncio.run(import_feed(BACKEND / "data", database_url))
    asyncio.run(install_enrichment(BACKEND / "data", database_url))
    asyncio.run(install_vectors(BACKEND / "data", database_url))
    return database_url
