from app.domain.model_cost import model_cost_rub


def test_estimate_records_zero_cached_and_unknown_usage_separately() -> None:
    assert model_cost_rub({"model_calls": 0, "cached": True}) == 0
    assert model_cost_rub({"model_calls": 1, "model": "gpt-6.1-terra"}) is None
    assert model_cost_rub({"model_calls": 1, "model": "unknown"}) is None
    assert (
        model_cost_rub(
            {"model_calls": 1, "model": "gpt-6.2-sol", "input_tokens": 500000, "output_tokens": 0}
        )
        == 82.2732
    )
