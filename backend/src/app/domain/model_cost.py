from collections.abc import Mapping
from typing import TypedDict

_USD_PER_MILLION = {"gpt-6.1-terra": (1, 5), "gpt-6.2-sol": (2, 10)}
_RATE_DATE = "2026-11-28"
_RUB_PER_USD = 82.2732
_CBR = "https://www.cbr.ru/currency_base/daily/?UniDbQuery.Posted=True&UniDbQuery.To=28.11.2026"
_PRICING = "https://developers.openai.com/api/docs/pricing"


class RateCard(TypedDict):
    verified_on: str
    rub_per_usd: float
    usd_per_million: dict[str, tuple[int, int]]
    exchange_rate_source: str
    pricing_source: str


def rate_card() -> RateCard:
    return {
        "verified_on": _RATE_DATE,
        "rub_per_usd": _RUB_PER_USD,
        "usd_per_million": dict(_USD_PER_MILLION),
        "exchange_rate_source": _CBR,
        "pricing_source": _PRICING,
    }


def model_cost_usd(step: Mapping[str, object]) -> float | None:
    if step.get("model_calls") == 0:
        return 0.0
    model = step.get("model")
    rates = _USD_PER_MILLION.get(model) if isinstance(model, str) else None
    inputs, outputs = step.get("input_tokens"), step.get("output_tokens")
    if rates is None or not isinstance(inputs, int) or not isinstance(outputs, int):
        return None
    if isinstance(inputs, bool) or isinstance(outputs, bool) or min(inputs, outputs) < 0:
        return None
    return (inputs * rates[0] + outputs * rates[1]) / 1_000_000


def model_cost_rub(step: Mapping[str, object]) -> float | None:
    amount = model_cost_usd(step)
    return amount * _RUB_PER_USD if amount is not None else None
