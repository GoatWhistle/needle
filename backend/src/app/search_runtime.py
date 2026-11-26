import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.adapter.embeddings.bge_m3 import BgeM3
from app.adapter.embeddings.snapshot import MODEL, REVISION
from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.normalization import normalize
from app.repository.index.bm25 import Bm25Index
from app.repository.index.suggest import PrefixIndex
from app.repository.index.vector import FaissIndex
from app.repository.postgres.uow import PostgresUnitOfWork
from app.task_runtime import build_tasks
from app.usecase.activity import SearchActivity
from app.usecase.interface.model import ConfiguredLanguageModel
from app.usecase.interface.tasks import TaskProviders
from app.usecase.search import Search


@dataclass(slots=True)
class SearchRuntime:
    engine: Search
    activity: SearchActivity
    tasks: TaskProviders | None


@asynccontextmanager
async def open_search(
    database_url: str | None,
    language: ConfiguredLanguageModel | None = None,
    timeout_s: float = 8.0,
    cache_only: bool = False,
) -> AsyncIterator[SearchRuntime | None]:
    if database_url is None:
        yield None
        return
    pool: AsyncConnectionPool[AsyncConnection[tuple[object, ...]]] = AsyncConnectionPool(
        database_url,
        min_size=1,
        max_size=8,
        open=False,
        timeout=10,
    )
    async with pool:

        def transaction() -> PostgresUnitOfWork:
            return PostgresUnitOfWork(pool)

        async with transaction() as tx:
            catalog = await tx.view.documents()
            rows = await tx.view.vectors(f"{MODEL}@{REVISION}")
        if not catalog.families or len(rows) != len(catalog.families) + len(catalog.categories):
            raise RuntimeError("Search catalog incomplete. Run the migration and seed services.")
        vectors = await asyncio.to_thread(FaissIndex, rows)
        del rows
        lexical = await asyncio.to_thread(Bm25Index, catalog, normalize)
        baseline = await asyncio.to_thread(Bm25Index, catalog, normalize, baseline=True)
        suggestions = await asyncio.to_thread(PrefixIndex, catalog, normalize)
        encoder = await asyncio.to_thread(BgeM3)
        try:
            tasks = build_tasks(language, transaction, timeout_s, cache_only)
            engine = Search(
                catalog,
                lexical,
                baseline,
                vectors,
                suggestions,
                encoder,
                transaction,
                infer,
                assemble,
                tasks=tasks,
            )
            yield SearchRuntime(engine, SearchActivity(transaction), tasks)
        finally:
            await encoder.aclose()
