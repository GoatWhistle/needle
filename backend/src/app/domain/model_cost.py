from collections.abc import Mapping

_USD_PER_MILLION = {"gpt-6.1-terra": (1, 5), "gpt-6.2-sol": (2, 10)}
_RUB_PER_USD = 82.313


def model_cost_rub(step: Mapping[str, object]) -> float | None:
    if step.get("model_calls") == 0:
        return 0.0
    model = step.get("model")
    rates = _USD_PER_MILLION.get(model) if isinstance(model, str) else None
    inputs, outputs = step.get("input_tokens"), step.get("output_tokens")
    if rates is None or not isinstance(inputs, int) or not isinstance(outputs, int):
        return None
    if min(inputs, outputs) < 0:
        return None
    return (inputs * rates[0] + outputs * rates[1]) / 1_000_000 * _RUB_PER_USD
