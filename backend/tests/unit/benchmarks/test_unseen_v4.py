from importlib import import_module
from pathlib import Path

import pytest

from app.domain.inference import JsonSchema

BENCHMARKS = Path(__file__).resolve().parents[3] / "benchmarks"


@pytest.fixture(autouse=True)
def benchmark_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(BENCHMARKS))


def card(family_id: int, role: str, state: str) -> JsonSchema:
    return {
        "family_id": family_id,
        "role": role,
        "available": True,
        "price_kopecks": 100,
        "constraint_checks": [{"field": "device", "state": state}],
    }


def label(query: str = "решение") -> JsonSchema:
    return {
        "id": query,
        "query": query,
        "stratum": "discovery",
        "expected_first": "tools that meet the requested purpose",
        "acceptable_first": [1],
        "acceptable_top_four": [1, 2, 3, 4],
        "absence": "none",
        "absence_evidence": "",
        "required_roles": [],
        "forbidden_roles": [],
        "alternatives": [],
        "credible_four": True,
        "review_evidence": ["pinned feed fixture"],
    }


def test_labelled_pending_offers_count_as_visible_without_counting_as_verified() -> None:
    scoring = import_module("v4_scoring")
    products = [card(1, "exact", "verified")]
    products.extend(card(index, "unverified", "unknown") for index in (2, 3, 4))
    result = {"groups": [{"products": products}]}
    score = scoring.score_search(label(), result)
    assert (score["visible"], score["verified"], score["unknown_labelled"]) == (4, 1, 3)
    assert score["credible_four_visible"] is True


def test_one_family_repeated_occupies_one_slot() -> None:
    scoring = import_module("v4_scoring")
    result = {"groups": [{"products": [card(1, "exact", "verified")] * 2}]}
    score = scoring.score_search(label(), result)
    assert score["visible"] == 1
    assert score["duplicates"] == [1]


def test_absent_brand_requires_an_explicit_explanation_or_labelled_alternative() -> None:
    scoring = import_module("v4_scoring")
    absent = dict(label(), absence="absent", acceptable_first=[], absence_evidence="no vendor")
    score = scoring.score_search(absent, {"groups": [], "trace": {"absent": True}})
    assert score["first_correct"] is False
    assert score["generic_empty"] is True


def test_freeze_requires_a_valid_date_and_token_unique_queries() -> None:
    scoring = import_module("v4_scoring")
    with pytest.raises(ValueError, match="date"):
        scoring.validate_labels({"queries": [label()]})
    with pytest.raises(ValueError, match="duplicate"):
        scoring.validate_labels(
            {"date": "2026-11-28", "queries": [label("Чёрный  цвет!"), label("черный цвет")]}
        )
    with pytest.raises(ValueError, match="duplicate"):
        scoring.validate_labels({"date": "2026-11-28", "queries": [label("цвет")]}, ["ЦВЕТ?"])


def test_run_artifacts_fail_loudly_on_missing_data_and_refuse_overwrite(tmp_path: Path) -> None:
    scoring = import_module("v4_scoring")
    path = tmp_path / "run.json"
    with pytest.raises(FileNotFoundError, match="run.json"):
        scoring.read_run(path, ["P01"])
    with pytest.raises(ValueError, match="date"):
        scoring.write_run(path, {"cases": [{"id": "P01", "passes": [{}]}]})
    with pytest.raises(ValueError, match="P01"):
        scoring.write_run(path, {"date": "2026-11-28", "cases": [{"id": "P01", "passes": []}]})
    payload = {
        "date": "2026-11-28",
        "cases": [{"id": "P01", "passes": [{"response": {"groups": []}}]}],
    }
    scoring.write_run(path, payload)
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        scoring.write_run(path, payload)
    assert path.read_bytes() == original
    assert scoring.read_run(path, ["P01"]) == payload
    with pytest.raises(ValueError, match="P02"):
        scoring.read_run(path, ["P01", "P02"])


def test_compressed_run_remains_lossless_and_cannot_replace_an_existing_run(tmp_path: Path) -> None:
    scoring = import_module("v4_scoring")
    path = tmp_path / "run.json.gz"
    payload = {
        "date": "2026-11-28",
        "cases": [{"id": "P01", "passes": [{"response": {"groups": []}}]}],
    }
    scoring.write_run(path, payload)
    assert path.read_bytes().startswith(b"\x1f\x8b")
    assert scoring.read_run(path, ["P01"]) == payload
    with pytest.raises(FileExistsError):
        scoring.write_run(path, payload)
