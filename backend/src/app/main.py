import json
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from copy import copy
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI

from app.adapter.decision.lexical import LexicalDecisionModel
from app.adapter.decision.system_one import SystemOneModel
from app.adapter.llm.openai_compatible import JsonMode, OpenAICompatibleModel
from app.adapter.log.stdlib import StdlibLogger
from app.adapter.speech.gigaam_http import GigaAMHttpRecognizer
from app.adapter.speech.unavailable import UnavailableSpeechRecognizer
from app.controller.errors import ErrorHandlers
from app.controller.router import api_router_v1
from app.domain.inference import Tier
from app.repository.evaluation_reports import PublishedReports
from app.search_runtime import open_search
from app.settings import (
    ConfigError,
    DecisionProvider,
    LanguageProvider,
    Settings,
    SpeechProvider,
    load_settings,
)
from app.simulate_traffic import scenarios
from app.usecase.browse_catalog import BrowseCatalog
from app.usecase.evaluation_reports import ListEvaluationRuns
from app.usecase.family_variants import FamilyVariants
from app.usecase.interface import DecisionModel, LanguageModel, Logger, SpeechRecognizer
from app.usecase.interface.model import ConfiguredLanguageModel
from app.usecase.synthetic_traffic import SimulateTraffic
from app.usecase.transcribe_query import TranscribeQuery


@dataclass(frozen=True, slots=True)
class Providers:
    decision: DecisionModel
    language: LanguageModel | None
    logger: Logger
    speech: SpeechRecognizer

    async def aclose(self) -> None:
        try:
            await self.decision.aclose()
        finally:
            await self.speech.aclose()


def build_decision_model(settings: Settings) -> DecisionModel:
    match settings.decision_provider:
        case DecisionProvider.LEXICAL:
            return LexicalDecisionModel()
        case DecisionProvider.SYSTEM_ONE:
            return SystemOneModel(
                base_url=settings.decision_url,
                api_key=settings.decision_api_key,
                timeout_s=settings.decision_timeout_s,
            )


def build_speech_recognizer(settings: Settings) -> SpeechRecognizer:
    match settings.speech_provider:
        case SpeechProvider.NONE:
            return UnavailableSpeechRecognizer()
        case SpeechProvider.GIGAAM:
            return GigaAMHttpRecognizer(settings.speech_url, settings.speech_timeout_s)


def has_login(path: Path) -> bool:
    try:
        auth = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return False
    if not isinstance(auth, dict):
        return False
    tokens = auth.get("tokens")
    return bool(
        auth.get("OPENAI_API_KEY") or isinstance(tokens, dict) and tokens.get("access_token")
    )


def build_openai_compatible(settings: Settings) -> OpenAICompatibleModel:
    if not settings.llm_base_url or not settings.llm_model:
        raise ConfigError("LANGUAGE_MODEL=openai_compatible needs LLM_BASE_URL and LLM_MODEL")
    return OpenAICompatibleModel(
        base_url=settings.llm_base_url,
        models={
            Tier.FAST: settings.llm_model,
            Tier.SMART: settings.llm_model_smart or settings.llm_model,
        },
        api_key=settings.llm_api_key,
        timeout_s=settings.language_timeout_s,
        json_mode=settings.llm_json_mode,
        price_usd_per_mtok=settings.llm_price_usd_per_mtok,
        extra_body=settings.llm_extra_body,
    )


def build_language_model(settings: Settings) -> ConfiguredLanguageModel | None:
    match settings.language_provider:
        case LanguageProvider.NONE:
            return None
        case LanguageProvider.OPENAI:
            if not settings.openai_api_key:
                raise ConfigError("LANGUAGE_MODEL=openai needs OPENAI_API_KEY")
            return OpenAICompatibleModel(
                base_url="https://api.openai.com/v1",
                models={
                    Tier.FAST: settings.openai_model,
                    Tier.SMART: settings.openai_model_smart or settings.openai_model,
                },
                api_key=settings.openai_api_key,
                timeout_s=settings.language_timeout_s,
                json_mode=JsonMode.SCHEMA,
                extra_body={"store": False},
                temperature=None,
            )
        case LanguageProvider.OPENAI_COMPATIBLE:
            return build_openai_compatible(settings)
        case LanguageProvider.AUTO if settings.llm_configured:
            return build_openai_compatible(settings)
        case LanguageProvider.CLAUDE:
            try:
                from app.adapter.llm.claude_agent import ClaudeAgentModel
            except ModuleNotFoundError as exc:
                raise _missing_llm_group(settings, exc) from exc
            return ClaudeAgentModel()
        case LanguageProvider.CODEX | LanguageProvider.AUTO:
            if settings.language_provider is LanguageProvider.AUTO:
                login = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
                if not has_login(login):
                    return None
            try:
                from app.adapter.llm.codex_agent import CodexAgentModel
            except ModuleNotFoundError as exc:
                if settings.language_provider is LanguageProvider.AUTO:
                    return None
                raise _missing_llm_group(settings, exc) from exc
            return CodexAgentModel(
                {tier: settings.codex_model for tier in Tier}, api_key=settings.openai_api_key
            )


def _missing_llm_group(settings: Settings, exc: ModuleNotFoundError) -> ConfigError:
    return ConfigError(
        f"LANGUAGE_MODEL={settings.language_provider.value} needs package {exc.name!r}; "
        "install the llm dependency group (uv sync --group llm) or build the image with LLM=true"
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or load_settings(os.environ)
    language = build_language_model(config)
    logger = StdlibLogger("uvicorn.error")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        providers = Providers(
            decision=build_decision_model(config),
            language=language,
            logger=logger,
            speech=build_speech_recognizer(config),
        )
        app.state.providers = providers
        app.state.transcribe_query = TranscribeQuery(providers.speech)
        mode = (
            "rules" if language is None else "cache_only" if config.language_cache_only else "live"
        )
        app.state.model_mode = mode
        logger.info(
            "language_tasks",
            mode=mode,
            provider=config.language_provider.value,
            models=",".join(dict.fromkeys(language.models.values())) if language else None,
        )
        app.state.evaluation_runs = ListEvaluationRuns(
            PublishedReports(Path(__file__).resolve().parents[2] / "data" / "evaluation")
        )
        try:
            async with open_search(
                config.database_url,
                language,
                config.language_timeout_s,
                config.language_cache_only,
                config.language_cache_namespace,
                refinement_deadline_s=config.refinement_deadline_s,
            ) as runtime:
                app.state.search = runtime.engine if runtime else None
                app.state.activity = runtime.activity if runtime else None
                app.state.analysis = runtime.analysis if runtime else None
                app.state.review = runtime.review if runtime else None
                app.state.assortment = runtime.assortment if runtime else None
                app.state.browse_catalog = (
                    await BrowseCatalog.load(runtime.engine.catalog, runtime.engine.uow)
                    if runtime
                    else None
                )
                app.state.family_variants = FamilyVariants(runtime.engine.uow) if runtime else None
                if runtime and os.environ.get("SEED_SYNTHETIC_TRAFFIC") == "true":
                    offline = copy(runtime.engine)
                    offline.tasks = None
                    source = Path(__file__).resolve().parents[2] / "benchmarks" / "eval-set-v1.json"
                    await SimulateTraffic(offline, offline.uow).execute(
                        "demo-v1", scenarios(source)
                    )
                yield
        finally:
            try:
                await providers.aclose()
            finally:
                if isinstance(language, OpenAICompatibleModel):
                    await language.aclose()

    app = FastAPI(title="app", lifespan=lifespan)
    ErrorHandlers(logger).register(app)
    app.include_router(api_router_v1)
    return app
