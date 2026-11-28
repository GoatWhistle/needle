from math import isclose

import pytest

from app.domain.model_cost import model_cost_rub, model_cost_usd, rate_card
from app.domain.model_usage import SearchObservation, aggregate, from_trace

TERRA = "gpt-6.1-terra"


def record(id_: str, **event: object) -> SearchObservation:
    steps = [dict(step="rewrite", origin="model", model=TERRA, **event)] if event else []
    return from_trace(
        id_,
        "lookup",
        {"model_calls": event.get("model_calls", 0), "repair_steps": steps},
        client_ms=100,
    )


def test_standard_list_price_uses_the_verified_exchange_rate() -> None:
    sample = {"model_calls": 1, "model": TERRA, "input_tokens": 10000, "output_tokens": 100}
    assert isclose(model_cost_usd(sample) or 0, 0.0105)
    assert isclose(model_cost_rub(sample) or 0, 0.8638686)
    assert rate_card()["rub_per_usd"] == 82.2732
    assert model_cost_usd(sample | {"input_tokens": None}) is None
    assert model_cost_usd(sample | {"model_calls": 0, "cached": True}) == 0


def test_aggregation_counts_triggered_searches_and_prices_missing_usage_separately() -> None:
    cold = [
        record(
            "1",
            status="rejected",
            reason="ungrounded",
            input_tokens=8000,
            output_tokens=80,
            model_calls=1,
            duration_ms=530,
            cached=False,
        ),
        record(
            "2",
            status="accepted",
            reason="grounded",
            input_tokens=9000,
            output_tokens=50,
            model_calls=1,
            duration_ms=620,
            cached=False,
        ),
        record(
            "3",
            status="failed",
            reason="timeout",
            input_tokens=None,
            output_tokens=None,
            model_calls=1,
            elapsed_ms=8000,
            cached=False,
        ),
        record("4"),
    ]
    repeat = [
        record("1", status="rejected", reason="ungrounded", model_calls=0, cached=True),
        record("2", status="accepted", reason="grounded", model_calls=0, cached=True),
        cold[2],
        record("4"),
    ]
    result = aggregate(cold, repeat)

    assert result["triggered_share"] == 0.75
    assert result["calls_per_triggered_search"] == 1
    assert result["unknown_token_calls"] == result["repeat_model_calls"] == 1
    assert isclose(result["unknown_token_share"], 1 / 3)
    assert isclose(result["known_usd"], 0.01765)
    assert isclose(result["imputed_usd"], 0.0094)
    step = result["steps"][0]
    assert step["name"] == "rewrite"
    assert step["mean_input_tokens"] == 8500
    assert step["max_input_tokens"] == 9000
    assert step["max_output_tokens"] == 80
    assert cold[2].steps[0].input_tokens is None
    assert cold[2].steps[0].outcome == "timeout"
    assert repeat[0].steps[0].cached
    assert repeat[0].steps[0].outcome == "rejected"


def test_no_observed_step_max_leaves_the_missing_call_unpriced() -> None:
    failed = record("1", status="failed", reason="provider_failure", model_calls=1, cached=False)
    result = aggregate([failed], [failed])
    assert result["known_usd"] == 0
    assert result["estimated_total_usd"] is None
    assert result["unpriced_calls"] == 1
    assert failed.steps[0].outcome == "error"


def test_trace_call_mismatch_cannot_silently_reduce_cost() -> None:
    with pytest.raises(ValueError, match="model call count"):
        from_trace("1", "bad", {"model_calls": 1, "steps": []}, client_ms=10)


def test_repair_telemetry_is_mirrored_in_the_accounting_steps() -> None:
    repair = {"step": "rewrite", "model_calls": 1, "model": TERRA, "reason": "timeout"}
    trace = {
        "steps": [repair | {"name": "query_rewrite"}],
        "repair_steps": [repair, {"step": "verdict", "reason": "timeout"}],
        "model_calls": 1,
    }
    row = from_trace("P07", "query", trace, client_ms=9000)
    assert row.model_calls == 1
    assert row.steps[0].name == "query_rewrite"
    assert row.verdict == "timeout"
