from pathlib import Path

from app.adapter.analyst.llm import LlmFailureAnalyst
from app.adapter.enrichment.llm import LlmFamilyEnricher
from app.adapter.feed.catalog_map import catalog_map
from app.adapter.intent.llm import LlmIntentParser
from app.adapter.intent.read_query import LlmQueryReader
from app.adapter.intent.select_candidates import LlmCandidateSelector
from app.adapter.judge.llm import LlmCandidateJudge
from app.domain.search import SearchCatalog
from app.usecase.interface.model import ConfiguredLanguageModel
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import TaskProviders
from app.usecase.model_search import ModelSearch
from app.usecase.task_execution import TaskExecutor


def build_tasks(
    language: ConfiguredLanguageModel | None,
    uow: UnitOfWorkFactory,
    timeout_s: float,
    cache_only: bool = False,
    cache_namespace: str = "",
) -> TaskProviders | None:
    if language is None:
        return None
    executor = TaskExecutor(language, uow, language.models, timeout_s, cache_only, cache_namespace)
    return TaskProviders(
        LlmIntentParser(executor),
        LlmCandidateJudge(executor),
        LlmFamilyEnricher(executor),
        LlmFailureAnalyst(executor),
    )


def build_model_search(
    language: ConfiguredLanguageModel,
    uow: UnitOfWorkFactory,
    catalog: SearchCatalog,
    deadline_s: float,
    timeout_s: float = 8.0,
    cache_only: bool = False,
    cache_namespace: str = "",
) -> ModelSearch:
    executor = TaskExecutor(language, uow, language.models, timeout_s, cache_only, cache_namespace)
    data = Path(__file__).resolve().parents[2] / "data/model_search"
    return ModelSearch(
        LlmQueryReader(executor, (data / "read-query.txt").read_text(encoding="utf-8")),
        LlmCandidateSelector(
            executor, (data / "select-candidates.txt").read_text(encoding="utf-8")
        ),
        catalog,
        catalog_map(catalog),
        uow,
        deadline_s,
    )
