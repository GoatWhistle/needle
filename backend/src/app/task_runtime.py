from app.adapter.analyst.llm import LlmFailureAnalyst
from app.adapter.enrichment.llm import LlmFamilyEnricher
from app.adapter.judge.offer_review import LlmOfferReviewer
from app.adapter.intent.llm import LlmIntentParser
from app.adapter.intent.rewrite import LlmQueryRewriter
from app.adapter.judge.llm import LlmCandidateJudge
from app.usecase.interface.model import ConfiguredLanguageModel
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import TaskProviders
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
        LlmQueryRewriter(executor),
        LlmOfferReviewer(executor),
    )
