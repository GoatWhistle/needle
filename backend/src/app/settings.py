from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from math import isfinite

from app.adapter.decision.system_one import TYPESAFE_URL


class DecisionProvider(StrEnum):
    LEXICAL = "lexical"
    SYSTEM_ONE = "system_one"


class LanguageProvider(StrEnum):
    NONE = "none"
    AUTO = "auto"
    CLAUDE = "claude"
    CODEX = "codex"


class ConfigError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str | None = None
    decision_provider: DecisionProvider = DecisionProvider.LEXICAL
    decision_url: str = TYPESAFE_URL
    decision_api_key: str | None = None
    decision_timeout_s: float = 10.0
    language_provider: LanguageProvider = LanguageProvider.NONE
    language_timeout_s: float = 8.0
    language_cache_only: bool = False
    language_cache_namespace: str = ""


def load_settings(env: Mapping[str, str]) -> Settings:
    cache_policy = (env.get("LANGUAGE_MODEL_CACHE_ONLY") or "false").lower()
    if cache_policy not in ("false", "true"):
        raise ConfigError("LANGUAGE_MODEL_CACHE_ONLY must be true or false")
    return Settings(
        database_url=env.get("DATABASE_URL") or None,
        decision_provider=_choice(
            env, "DECISION_MODEL", DecisionProvider, DecisionProvider.LEXICAL
        ),
        decision_url=env.get("DECISION_MODEL_URL") or TYPESAFE_URL,
        decision_api_key=env.get("DECISION_MODEL_API_KEY") or None,
        decision_timeout_s=_positive(env, "DECISION_MODEL_TIMEOUT_S", 10.0),
        language_cache_namespace=env.get("LANGUAGE_MODEL_CACHE_NAMESPACE", ""),
        language_cache_only=cache_policy == "true",
        language_timeout_s=_positive(env, "LANGUAGE_MODEL_TIMEOUT_S", 8.0),
        language_provider=_choice(env, "LANGUAGE_MODEL", LanguageProvider, LanguageProvider.NONE),
    )


def _choice[E: StrEnum](env: Mapping[str, str], name: str, kind: type[E], default: E) -> E:
    raw = env.get(name) or default.value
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
