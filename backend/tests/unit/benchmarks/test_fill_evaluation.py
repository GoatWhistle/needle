import json
from dataclasses import replace
from importlib import import_module
from pathlib import Path

import httpx
import pytest

from app.domain.evaluation import Reference

BENCHMARKS = Path(__file__).resolve().parents[3] / "benchmarks"


@pytest.fixture(autouse=True)
def benchmark_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(BENCHMARKS))


def test_acceptability_and_compatibility_use_first_four_display_slots() -> None:
    observations = import_module("fill_observations")
    case = import_module("observations").Case(
        "x",
        "q",
        "organizer",
        Reference("family", frozenset({2, 5}), None, None),
        frozenset({2, 5}),
        (),
    )
    proof = {
        "source_family_id": -20,
        "source_position_id": -120,
        "target_family_id": 2,
        "target_position_id": 102,
        "rule_reason": "license service",
        "matched": {"os": ["linux"], "platform": ["x86-64"]},
    }
    products = [
        {
            "family_id": family,
            "position_id": family + 100,
            "role": role,
            "compatibility": proof if role == "complement" else None,
            "available": role != "unpriced",
            "price_kopecks": 0 if role == "unpriced" else 100,
        }
        for family, role in (
            (1, "exact"),
            (3, "replacement"),
            (2, "complement"),
            (4, "unpriced"),
            (5, "exact"),
        )
    ]
    trace = [observations.trace_identity(product) for product in products[:4]]
    response = {
        "groups": [{"label": "results", "category_id": None, "products": products}],
        "trace": {
            "model_calls": 0,
            "top_four": [{"label": "results", "category_id": None, "products": trace}],
        },
    }
    audited = observations.audit(case, response)
    assert audited.filled
    assert audited.shortfall
    assert not audited.failed
    assert not audited.hit
    group = audited.groups[0]
    assert group.priced_matches == 2
    assert group.complements[0]["verified"]
    assert "mixed priced and unpriced slots" in group.violations
    assert audited.violations == ("unpriced and priced products coexist across the response",)

    second_group = observations.audit_group(
        case,
        {"label": "another group", "category_id": 5, "products": [products[4]]},
        None,
    )
    assert second_group.acceptable_hits == [5]
    assert not replace(audited, groups=(group, second_group)).hit

    trace[2] = {**trace[2], "compatibility": {**proof, "matched": {"os": ["windows"]}}}
    products[0]["family_id"] = 3
    products[0]["role"] = "replacement"
    products[1]["role"] = "exact"
    failed = observations.audit(case, response)
    assert not failed.filled
    failed_group = failed.groups[0]
    assert "duplicate families" in failed_group.violations
    assert "role order" in failed_group.violations
    assert not failed_group.complements[0]["verified"]


def test_http_errors_are_not_empty_results() -> None:
    case = import_module("observations").Case(
        "x", "q", "edge", Reference("missing", frozenset(), None, None), frozenset(), ()
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/evaluation/search"
        body = json.loads(request.content)
        assert body["engine"] == "smart"
        if body["query"] == "q":
            return httpx.Response(503)
        return httpx.Response(
            200,
            json={**body, "groups": [], "trace": {"model_calls": 0, "top_four": []}},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        fetch = import_module("fill_http").fetch
        error = fetch(client, "http://test/api/v1", case)
        empty_case = replace(case, query="empty")
        empty = fetch(client, "http://test/api/v1", empty_case)
    summary = import_module("fill_report").summarize([error, empty])
    assert error.status == "http_error"
    assert not error.empty
    assert empty.empty
    assert summary.empty.numerator == 1
    assert summary.empty.denominator == 1
    assert summary.filled.denominator == 2
    assert summary.errors.numerator == 1
    assert summary.errors.denominator == 2
    assert summary.compatibility.denominator == 0
    assert summary.compatibility.value is None


def test_publication_preserves_run_one_and_refuses_overwrites(tmp_path: Path) -> None:
    report = import_module("fill_report")
    before = b"header\r\n<!-- evaluation:run-1:start -->\r\nfirst\r\n"
    marker = b"<!-- evaluation:run-1:end -->"
    after = b"\r\n\r\nfooter\r\n"
    evidence = tmp_path / "evidence.md"
    evidence.write_bytes(before + marker + after)
    output = tmp_path / "fill-e1b.json"
    report.publish(output, {"run": "fill-e1b"}, evidence, "new\nlines")
    assert evidence.read_bytes() == (
        before + marker + b"\r\n\r\n<!-- evaluation:fill-e1b:start -->\r\n"
        b"new\r\nlines\r\n<!-- evaluation:fill-e1b:end -->" + after
    )
    assert json.loads(output.read_bytes()) == {"run": "fill-e1b"}
    with pytest.raises(ValueError, match="already been published"):
        report.publish(tmp_path / "other.json", {}, evidence, "replace")
    evidence.write_bytes(before + marker + after)
    with pytest.raises(FileExistsError):
        report.publish(output, {}, evidence, "replace")
    assert json.loads(output.read_bytes()) == {"run": "fill-e1b"}
    assert evidence.read_bytes() == before + marker + after


def test_named_unavailable_card_leaves_four_verified_replacement_slots() -> None:
    observations = import_module("fill_observations")
    case = import_module("observations").Case(
        "cad",
        "autocad",
        "replacement",
        Reference("family", frozenset({1}), None, None),
        frozenset({2, 3, 4, 5}),
        (),
    )
    products = [
        {
            "family_id": i,
            "position_id": i,
            "role": "requested" if i == 1 else "replacement",
            "price_kopecks": 0 if i == 1 else 500,
            "available": i != 1,
            "compatibility": None,
        }
        for i in range(1, 6)
    ]
    group = {"label": "results", "category_id": None, "products": products}
    trace = {**group, "products": [observations.trace_identity(p) for p in products[1:]]}
    checked = observations.audit_group(case, group, trace)
    assert not checked.violations
    assert checked.acceptable_hits == [2, 3, 4, 5]
    assert checked.priced_matches == 4
