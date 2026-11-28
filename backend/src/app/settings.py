import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from math import isfinite
from typing import Any

from app.adapter.decision.system_one import TYPESAFE_URL
from app.adapter.llm.openai_compatible import JsonMode

DEFAULT_OPENAI_MODEL = "gpt-4.1-mini"


class DecisionProvider(StrEnum):
    LEXICAL = "lexical"
    SYSTEM_ONE = "system_one"


class LanguageProvider(StrEnum):
    NONE = "none"
    AUTO = "auto"
    CLAUDE = "claude"
    CODEX = "codex"
    OPENAI = "openai"
    OPENAI_COMPATIBLE = "openai_compatible"


class SpeechProvider(StrEnum):
    NONE = "none"
    GIGAAM = "gigaam"


class ConfigError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Settings:
    codex_model: str = "gpt-6.2-sol"
    openai_api_key: str | None = field(default=None, repr=False)
    openai_model: str = DEFAULT_OPENAI_MODEL
    openai_model_smart: str | None = None
    database_url: str | None = None
    decision_provider: DecisionProvider = DecisionProvider.LEXICAL
    decision_url: str = TYPESAFE_URL
    decision_api_key: str | None = None
    decision_timeout_s: float = 10.0
    language_provider: LanguageProvider = LanguageProvider.NONE
    refinement_deadline_s: float = 8.0
    language_timeout_s: float = 8.0
    language_cache_only: bool = False
    language_cache_namespace: str = ""
    llm_base_url: str | None = None
    llm_api_key: str | None = field(default=None, repr=False)
    llm_model: str | None = None
    llm_model_smart: str | None = None
    llm_json_mode: JsonMode | None = None
    llm_price_usd_per_mtok: tuple[float, float] | None = None
    llm_extra_body: dict[str, Any] = field(default_factory=dict)
    speech_provider: SpeechProvider = SpeechProvider.NONE
    speech_url: str = "http://speech:8000"
    speech_timeout_s: float = 10.0

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_base_url and self.llm_model)


def load_settings(env: Mapping[str, str]) -> Settings:
    cache_policy = (env.get("LANGUAGE_MODEL_CACHE_ONLY") or "false").lower()
    if cache_policy not in ("false", "true"):
        raise ConfigError("LANGUAGE_MODEL_CACHE_ONLY must be true or false")
    return Settings(
        codex_model=env.get("CODEX_MODEL") or "gpt-6.2-sol",
        openai_api_key=env.get("OPENAI_API_KEY", "").strip() or None,
        openai_model=env.get("OPENAI_MODEL", "").strip() or DEFAULT_OPENAI_MODEL,
        openai_model_smart=env.get("OPENAI_MODEL_SMART", "").strip() or None,
        database_url=env.get("DATABASE_URL") or None,
        decision_provider=_choice(
            env, "DECISION_MODEL", DecisionProvider, DecisionProvider.LEXICAL
        ),
        decision_url=env.get("DECISION_MODEL_URL") or TYPESAFE_URL,
        decision_api_key=env.get("DECISION_MODEL_API_KEY") or None,
        decision_timeout_s=_positive(env, "DECISION_MODEL_TIMEOUT_S", 10.0),
        language_cache_namespace=env.get("LANGUAGE_MODEL_CACHE_NAMESPACE", ""),
        language_cache_only=cache_policy == "true",
        refinement_deadline_s=_positive(env, "REFINEMENT_DEADLINE_S", 8.0),
        language_timeout_s=_positive(env, "LANGUAGE_MODEL_TIMEOUT_S", 8.0),
        language_provider=_choice(env, "LANGUAGE_MODEL", LanguageProvider, LanguageProvider.NONE),
        llm_base_url=env.get("LLM_BASE_URL") or None,
        llm_api_key=env.get("LLM_API_KEY") or None,
        llm_model=env.get("LLM_MODEL") or None,
        llm_model_smart=env.get("LLM_MODEL_SMART") or None,
        llm_json_mode=_optional_choice(env, "LLM_JSON_MODE", JsonMode),
        llm_price_usd_per_mtok=_price(env, "LLM_PRICE_USD_PER_MTOK"),
        llm_extra_body=_object(env, "LLM_EXTRA_BODY"),
        speech_provider=_choice(env, "SPEECH_RECOGNIZER", SpeechProvider, SpeechProvider.NONE),
        speech_url=env.get("SPEECH_URL") or "http://speech:8000",
        speech_timeout_s=_positive(env, "SPEECH_TIMEOUT_S", 10.0),
    )


def _optional_choice[E: StrEnum](env: Mapping[str, str], name: str, kind: type[E]) -> E | None:
    return _choice(env, name, kind, None) if env.get(name) else None


def _choice[E: StrEnum](env: Mapping[str, str], name: str, kind: type[E], default: E | None) -> E:
    raw = env.get(name) or (default.value if default else "")
    try:
        return kind(raw)
    except ValueError:
        allowed = ", ".join(member.value for member in kind)
        raise ConfigError(f"{name}={raw!r} is not supported; use one of: {allowed}") from None


def _positive(env: Mapping[str, str], name: str, default: float) -> float:
    raw = env.get(name)
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError(f"{name}={raw!r} is not a number") from None
    if not isfinite(value) or value <= 0:
        raise ConfigError(f"{name}={raw!r} must be positive")
    return value


def _price(env: Mapping[str, str], name: str) -> tuple[float, float] | None:
    raw = env.get(name)
    if not raw:
        return None
    parts = raw.split(",")
    try:
        values = tuple(float(part) for part in parts)
    except ValueError:
        values = ()
    if len(values) != 2 or not all(isfinite(v) and v >= 0 for v in values):
        raise ConfigError(f"{name}={raw!r} must be two non-negative numbers: input,output")
    return values[0], values[1]


def _object(env: Mapping[str, str], name: str) -> dict[str, Any]:
    raw = env.get(name)
    if not raw:
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = None
    if not isinstance(value, dict):
        raise ConfigError(f"{name} must be a JSON object")
    return value
