import asyncio
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import pytest

from app.domain.assembly import assemble
from app.domain.evaluation import Reference
from app.domain.search import Intent, SearchCatalog, SearchFamily
from app.domain.search_alias import SearchAlias
from app.repository.evaluation_cases import load_evaluation_cases
from app.repository.memory.uow import MemoryStore
from app.usecase.check_proposal import CheckProposal, InvalidObservation, observe
from app.usecase.dto import Position
from app.usecase.fill_trace import fill_trace
from app.usecase.search import Search
from app.usecase.search_results import FillRole, Group, Product, SearchResult

FROZEN = Path(__file__).resolve().parents[3] / "benchmarks/eval-set-v1.json"
ALIAS = SearchAlias("skaner-vs", 46421)


def product(fid: int, role: FillRole = "exact") -> Product:
    return Product(
        family_id=fid,
        name="Scanner",
        vendor="Vendor",
        vendor_slug="vendor",
        category_id=2,
        category="Systems",
        product_type="software",
        position_id=fid + 1,
        position_name="Offer",
        attributes={},
        price_kopecks=1,
        old_price_kopecks=0,
        available=True,
        url="",
        picture_url=None,
        variant_count=1,
        verdict="exact",
        role=role,
        in_stock=True,
    )


def result(query: str, products: list[Product]) -> SearchResult:
    group = Group(
        label="results",
        category_id=None,
        products=products,
        shortfall=4 - sum(p.role in ("exact", "replacement") for p in products),
    )
    return SearchResult(
        search_id=uuid4(),
        session_id=uuid4(),
        query=query,
        engine="smart",
        intent=Intent(normalized=query),
        ambiguous=False,
        first_category=None,
        category_vendor=None,
        groups=[group],
        blocks=[],
        available_count=len(products),
        trace={"model_calls": 0, **fill_trace([group], baseline=False)},
    )


def test_actual_search_preview_no_journal_or_models_and_all_frozen_cases() -> None:
    store = MemoryStore()
    f = SearchFamily(
        id=ALIAS.family_id,
        name="Scanner",
        vendor="vendor",
        vendor_name="Vendor",
        category_id=2,
        category="Systems",
        product_type="software",
        description="",
        variant_count=1,
        available_count=1,
        popularity=0,
        margin=0,
    )
    p = Position(
        id=7,
        family_id=f.id,
        name="Scanner",
        url="",
        description="",
        price=100,
        old_price=0,
        available=True,
        picture_url=None,
        attributes={"Тип лицензии": ["Полная версия"]},
    )
    store.state.catalog.positions[p.id] = p
    index = Mock()
    index.search.return_value = []
    encoder = AsyncMock()
    encoder.embed_queries.return_value = [[0.0]]
    tasks = Mock()
    search = Search(
        SearchCatalog({f.id: f}, {}),
        index,
        index,
        index,
        Mock(),
        encoder,
        store.transaction,
        lambda q, _: Intent(normalized=q),
        assemble,
        tasks=tasks,
    )
    cases = load_evaluation_cases(FROZEN)
    evidence = asyncio.run(CheckProposal(search, cases).evaluate(ALIAS, (ALIAS.text,)))
    assert evidence and evidence["sample_size"] == 64
    assert evidence["dictionary_revision"] == 0
    assert evidence["cluster"]["cases"] == [
        {"query": "skaner-vs", "before": [], "after": [ALIAS.family_id]}
    ]
    assert evidence["reference_first"] == {"before": 0, "after": 1, "total": 58}
    assert evidence["acceptable_slots"] == {"before": 0, "after": 1, "total": 232}
    assert len(evidence["frozen_cases"]) == 64
    assert encoder.embed_queries.await_count == 65
    assert store.state.journal.records == {} and store.state.lexicon.accepted == {}
    assert search.tasks is tasks and not tasks.mock_calls


@pytest.mark.parametrize("regression", ["first", "acceptable", "revision", "invalid"])
def test_gate_blocks_per_case_losses_and_revision_race(regression: str) -> None:
    store = MemoryStore()
    cases = load_evaluation_cases(FROZEN)
    original = next(c for c in cases.cases if c.query == ALIAS.text)
    wrong_target = 123456
    alias = SearchAlias(ALIAS.text, wrong_target)

    async def execute(
        q: str, session: UUID, *, log: bool, preview_alias: SearchAlias | None
    ) -> SearchResult:
        assert not log
        if regression == "revision" and preview_alias:
            store.state.lexicon.accepted["other"] = 42
        if regression == "invalid" and q == "astra linux":
            bad = result(q, [product(1), product(1)])
            return bad
        if q != ALIAS.text:
            return result(q, [])
        if regression == "first":
            return result(
                q,
                [product(wrong_target), product(ALIAS.family_id)]
                if preview_alias
                else [product(ALIAS.family_id)],
            )
        if regression == "acceptable":
            return result(
                q,
                [product(wrong_target)]
                if preview_alias
                else [product(42), product(next(iter(original.acceptable)))],
            )
        return result(q, [product(wrong_target)] if preview_alias else [])

    search = Mock(uow=store.transaction, execute=AsyncMock(side_effect=execute))
    assert asyncio.run(CheckProposal(search, cases).evaluate(alias, (alias.text,))) is None


def test_landing_and_priced_only_observation() -> None:
    frozen = load_evaluation_cases(FROZEN)
    case = replace(
        frozen.cases[0],
        reference=Reference("category", frozenset(), 2, "vendor"),
        acceptable=frozenset({3}),
    )
    observation, _ = observe(replace(result("q", []), first_category=2, category_vendor="vendor"))
    assert observation.score(case) == (True, 0)
    for bad in (
        [product(1, "replacement"), product(2, "exact")],
        [product(3, "complement")],
        [product(1), replace(product(2, "unpriced"), available=False)],
        [replace(product(2), price_kopecks=0)],
    ):
        with pytest.raises(InvalidObservation):
            observe(result("q", bad))
    unpriced = replace(product(3, "unpriced"), price_kopecks=0, available=False)
    obs, _ = observe(result("q", [unpriced]))
    assert obs.score(case) == (True, 0)


def test_modified_frozen_file_rejected(tmp_path: Path) -> None:
    copy = tmp_path / "changed.json"
    copy.write_bytes(FROZEN.read_bytes() + b" ")
    with pytest.raises(ValueError, match="SHA-256"):
        load_evaluation_cases(copy)


def test_operational_failure_cannot_produce_proposal_evidence() -> None:
    store = MemoryStore()
    search = Mock(uow=store.transaction, execute=AsyncMock(side_effect=TimeoutError()))
    gate = CheckProposal(search, load_evaluation_cases(FROZEN))
    assert asyncio.run(gate.evaluate(ALIAS, (ALIAS.text,))) is None


def test_requested_card_preserves_reference_first_and_all_four_priced_slots() -> None:
    requested = replace(product(1, "requested"), available=False, in_stock=False)
    alternatives = [product(fid, "replacement") for fid in (2, 3, 4, 5)]
    response = result("q", [requested, *alternatives])
    response = replace(response, intent=replace(response.intent, family_id=1))
    observation, _ = observe(response)
    case = replace(
        load_evaluation_cases(FROZEN).cases[0],
        reference=Reference("family", frozenset({1}), None, None),
        acceptable=frozenset({2, 3, 4, 5}),
    )
    assert observation.score(case) == (True, 4)
    assert response.trace["priced_matches"] == 4
    assert response.trace["has_priced_match"] is True
    with pytest.raises(InvalidObservation):
        observe(replace(response, intent=replace(response.intent, family_id=6)))
