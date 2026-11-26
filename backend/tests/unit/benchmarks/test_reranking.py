from dataclasses import replace
from importlib import import_module
from json import loads
from pathlib import Path
from unittest.mock import Mock

import httpx
import pytest

from app.domain.evaluation import Reference


@pytest.fixture(autouse=True)
def benchmark_imports(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[3] / "benchmarks"))


def item(fid: int, role: str) -> dict[str, object]:
    return {
        "family_id": fid,
        "position_id": 100 + fid,
        "name": f"Family {fid}",
        "vendor": "Vendor",
        "category": "Cat",
        "category_id": 20,
        "vendor_slug": "vendor",
        "price_kopecks": 125,
        "available": True,
        "role": role,
        "compatibility": None,
    }


def test_pinned_primary_stable_ties_and_role_slots() -> None:
    rank = import_module("rerank_pair").reordered
    cards = [
        item(1, "exact"),
        item(2, "exact"),
        item(3, "replacement"),
        item(4, "replacement"),
        item(5, "exact"),
        item(6, "complement"),
    ]
    scores: dict[int, float] = {102: 99, 103: 2, 104: 2}
    assert rank(cards, 1, scores) == cards
    scores[104] = 3
    assert rank(cards, 1, scores) == [cards[i] for i in (0, 1, 3, 2, 4, 5)]
    scores[102] = float("nan")
    with pytest.raises(ValueError, match="Non-finite"):
        rank(cards, 1, scores)


def test_paired_http_and_catalog_descriptions_preserve_first_category() -> None:
    pair = import_module("rerank_run")
    case = import_module("observations").Case(
        "customer",
        "request",
        "organizer",
        Reference("category", frozenset(), 20, "vendor"),
        frozenset(),
        (),
    )
    products = [item(1, "exact"), item(2, "exact")]
    group = {"products": products, "label": "result", "category_id": None}

    def respond(req: httpx.Request) -> httpx.Response:

        body = loads(req.content)
        result = dict(
            **body,
            groups=[group],
            trace={"model_calls": 0},
            first_category=20,
            category_vendor="vendor",
            intent={"family_id": None},
        )
        pair.reordered_trace(result)
        return httpx.Response(200, json=result)

    model = Mock()
    model.score.return_value = [0, 1]
    db = Mock()
    db.execute.return_value = [(102, 2, "Offer B"), (101, 1, "Offer A")]
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        row = pair.evaluate(case, "http://bench.test/api/v1", client, db, model)
    assert row.before and row.after
    assert (row.first_before, row.first_after) == (1, 2)
    assert not row.before_violations and not row.after_violations
    model.score.assert_called_once_with(
        "request", ["Family 1\nVendor\nCat\nOffer A", "Family 2\nVendor\nCat\nOffer B"]
    )


def test_gain_requires_retaining_every_organizer_hit_and_eligible_case() -> None:
    module = import_module("rerank_pair")
    base = module.Pair("0", "q", "organizer", None, None, None, True, True, 1, 1, 2, [], [], [])
    rows = [replace(base, id=str(i)) for i in range(10)]
    rows += [
        replace(base, id="gain", stratum="variant", before=False),
        replace(base, id="ambiguous", stratum="variant", before=None, after=None),
    ]
    report = module.summary(rows)
    assert report["keep"]
    assert (
        report["reference_first_before"]["denominator"]
        == report["reference_first_after"]["denominator"]
        == 11
    )
    assert report["organizer_original_hits"] == [str(i) for i in range(10)]
    rows[0] = replace(rows[0], after=False)
    rows.append(replace(rows[-2], id="another-gain"))
    assert not module.summary(rows)["keep"]
    assert module.summary(rows)["organizer_lost_hits"] == ["0"]
    rows[0] = replace(rows[0], after=True, after_violations=["mixed priced and unpriced"])
    assert not module.summary(rows)["keep"]
