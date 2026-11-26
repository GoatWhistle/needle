import json
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.domain.evaluation import Reference


@pytest.fixture(autouse=True)
def benchmark_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3] / "benchmarks"))


def write_run(path: Path, number: int, result: dict[str, object]) -> None:
    path.write_text(
        json.dumps(
            {
                "run": number,
                "started_at": "2026-11-26T13:00:00+00:00",
                "eval_set_sha256": "frozen",
                "store_sha256": "store",
                "cases": [{"id": "a", "query": "Alpha", "engines": {"smart": result}}],
            }
        )
    )


def result() -> dict[str, object]:
    return {
        "status": "ok",
        "reference_first": False,
        "precision_at_4": 1,
        "four_available": True,
        "empty": False,
        "clarification": None,
        "model_mode": "rules",
        "model_steps": [],
        "model_calls": 0,
    }


def inputs() -> SimpleNamespace:
    case = import_module("observations").Case(
        "a",
        "Alpha",
        "organizer",
        Reference("family", frozenset({3}), None, None),
        frozenset({3}),
        (),
    )
    return SimpleNamespace(eval_hash="frozen", store_hash="store", cases=(case,))


def test_report_preserves_mixed_deltas_timeouts_and_token_coverage(tmp_path: Path) -> None:
    pair = import_module("model_pair")
    report = import_module("model_pair_report")
    path = tmp_path / "run.json"
    write_run(path, 3, result())
    before = pair.read_run(path, inputs(), 3)
    confirmed = {
        "name": "intent_refinement",
        "model_calls": 1,
        "source": "model",
        "reason": "accepted",
        "task_ms": 400,
        "input_tokens": 50,
        "output_tokens": 9,
        "cached": False,
    }
    timeout = {
        **confirmed,
        "name": "candidate_judge",
        "source": "rules",
        "reason": "timeout",
        "input_tokens": None,
        "output_tokens": None,
        "task_ms": 900,
    }
    write_run(
        path,
        4,
        {
            **result(),
            "reference_first": True,
            "precision_at_4": 0,
            "model_mode": "live",
            "model_steps": [confirmed, timeout],
            "model_calls": 2,
        },
    )
    markdown = report.render(before, pair.read_run(path, inputs(), 4))
    assert "0/1 | 1/1 | +100.00" in markdown
    assert "1/4 | 0/4 | -25.00" in markdown
    assert "рост и снижение | 2" in markdown
    assert "1/2 (50.0%)" in markdown
    assert "н/д (0/1)" in markdown and "900 / 900 (1)" in markdown


def test_failed_http_is_excluded_from_quality_and_calls(tmp_path: Path) -> None:
    path = tmp_path / "failed.json"
    r = result()
    r.update(dict.fromkeys(("reference_first", "precision_at_4", "four_available", "empty")))
    r.update(status="http_error", model_calls=None, model_mode=None)
    write_run(path, 4, r)
    run = import_module("model_pair").read_run(path, inputs(), 4)
    assert run.samples[0].status == "http_error" and run.samples[0].calls is None


@pytest.mark.parametrize("invalid", ["id", "hash", "duplicate", "call_count", "status"])
def test_unequal_cases_and_inconsistent_measurements_raise(tmp_path: Path, invalid: str) -> None:
    path = tmp_path / "bad.json"
    row = result()
    if invalid == "call_count":
        row["model_calls"] = 1
    if invalid == "status":
        row["status"] = "http_error"
    write_run(path, 3, row)
    data = json.loads(path.read_text())
    if invalid == "id":
        data["cases"][0]["id"] = "b"
    if invalid == "duplicate":
        data["cases"] *= 2
    if invalid == "hash":
        data["eval_set_sha256"] = "another"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        import_module("model_pair").read_run(path, inputs(), 3)
