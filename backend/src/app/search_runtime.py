import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.adapter.embeddings.bge_m3 import BgeM3
from app.adapter.embeddings.snapshot import MODEL, REVISION
from app.adapter.feed.category_intents import read_category_intents
from app.adapter.feed.jargon_dictionary import read_jargon_dictionary
from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.normalization import normalize
from app.repository.evaluation_cases import load_evaluation_cases
from app.repository.index.bm25 import Bm25Index
from app.repository.index.suggest import PrefixIndex
from app.repository.index.vector import FaissIndex
from app.repository.postgres.uow import PostgresUnitOfWork
from app.task_runtime import build_model_search, build_tasks
from app.usecase.activity import SearchActivity
from app.usecase.analysis import RunAnalysis
from app.usecase.check_proposal import CheckProposal
from app.usecase.interface.model import ConfiguredLanguageModel
from app.usecase.interface.tasks import TaskProviders
from app.usecase.review_proposal import ReviewProposal
from app.usecase.search import Search


@dataclass(slots=True)
class SearchRuntime:
    engine: Search
    activity: SearchActivity
    tasks: TaskProviders | None
    analysis: RunAnalysis
    review: ReviewProposal


@asynccontextmanager
async def open_search(
    database_url: str | None,
    language: ConfiguredLanguageModel | None = None,
    timeout_s: float = 8.0,
    cache_only: bool = False,
    cache_namespace: str = "",
    model_deadline_s: float = 45.0,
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
        search_data = Path(__file__).resolve().parents[2] / "data/search"
        scopes = read_category_intents(search_data / "category-intents-v1.json", catalog)
        catalog = replace(catalog, scopes=scopes)
        catalog = replace(
            catalog,
            jargon=read_jargon_dictionary(search_data / "jargon-dictionary-v1.json", catalog),
        )
        vectors = await asyncio.to_thread(FaissIndex, rows)
        del rows
        lexical = await asyncio.to_thread(Bm25Index, catalog, normalize)
        baseline = await asyncio.to_thread(Bm25Index, catalog, normalize, baseline=True)
        suggestions = await asyncio.to_thread(PrefixIndex, catalog, normalize)
        encoder = await asyncio.to_thread(BgeM3)
        try:
            tasks = build_tasks(language, transaction, timeout_s, cache_only, cache_namespace)
            model_search = (
                build_model_search(
                    language,
                    transaction,
                    catalog,
                    model_deadline_s,
                    timeout_s,
                    cache_only,
                    cache_namespace,
                )
                if language is not None
                else None
            )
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
                cache_only=cache_only,
                model_search=model_search,
            )
            cases = load_evaluation_cases(
                Path(__file__).resolve().parents[2] / "benchmarks" / "eval-set-v1.json"
            )
            gate = CheckProposal(engine, cases)
            absent = {c.id: c.query for c in cases.cases if c.reference.kind == "missing"}
            yield SearchRuntime(
                engine,
                SearchActivity(
                    transaction,
                    absent,
                ),
                tasks,
                RunAnalysis(
                    transaction,
                    engine,
                    gate,
                    tasks.analyst if tasks else None,
                    probe=gate.batch,
                    absent_cases=absent,
                ),
                ReviewProposal(transaction, gate, catalog),
            )
        finally:
            await encoder.aclose()
