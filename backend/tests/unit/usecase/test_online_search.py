import asyncio
from dataclasses import replace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.domain.assembly import assemble
from app.domain.errors import ModelFailure
from app.domain.grounding import grounded_intent, grounded_verdicts
from app.domain.inference import Usage
from app.domain.search import Hit, Intent, SearchCatalog, SearchFamily
from app.repository.memory.uow import MemoryStore
from app.usecase.dto import Position
from app.usecase.interface.tasks import TaskAnswer, TaskProviders, Verdict
from app.usecase.search import Search

USAGE = Usage("test-model", 5, 11, 7)
QUERY = "protect files"


def card(fid: int) -> SearchFamily:
    return SearchFamily(
        id=fid,
        name=f"Disk backup {fid}.1",
        description="store file copies",
        vendor="acme",
        vendor_name="Acme",
        category_id=20,
        category="Software",
        product_type="software",
        variant_count=1,
        available_count=1,
        popularity=0,
        margin=0,
    )


def search(parser: AsyncMock, judge: AsyncMock, confidence: float = 0.35) -> tuple[Search, Mock]:
    cards = {i: card(i) for i in range(1, 7)}
    lexical = Mock()
    lexical.search.return_value = [Hit(id=i, kind="family", score=1.0) for i in cards]
    vectors = Mock()
    vectors.search.return_value = []
    encoder = AsyncMock()
    encoder.embed_queries.return_value = [[1.0]]
    store = MemoryStore()
    for c in cards.values():
        store.state.catalog.positions[c.id] = Position(
            id=c.id,
            family_id=c.id,
            name=c.name,
            description="",
            url="",
            price=100,
            old_price=0,
            available=True,
            picture_url=None,
            attributes={"Тип лицензии": ["Полная версия"]},
        )
    engine = Search(
        SearchCatalog(cards, {}),
        lexical,
        lexical,
        vectors,
        Mock(),
        encoder,
        store.transaction,
        lambda query, _: Intent(normalized=query, confidence=confidence),
        assemble,
        tasks=TaskProviders(parser, judge, Mock(), Mock()),
    )
    return engine, lexical


def test_rewrite_retrieves_again_and_judge_controls_primary_before_fill() -> None:
    parser, judge = AsyncMock(), AsyncMock()
    parser.parse.return_value = TaskAnswer(Intent(normalized="disk backup"), USAGE, True)
    judge.judge.return_value = TaskAnswer(
        (Verdict(1, "irrelevant"), Verdict(2, "substitute"), Verdict(3, "irrelevant")), USAGE, False
    )
    engine, lexical = search(parser, judge)
    for i in (5, 6):
        engine.catalog.families[i] = replace(engine.catalog.families[i], vendor="second")
    result = asyncio.run(engine.execute(QUERY, uuid4(), delivery="initial"))
    assert [call.args[0] for call in lexical.search.call_args_list] == [QUERY, "disk бэкап"]
    assert [(p.family_id, p.role) for p in result.groups[0].products] == [
        (4, "exact"),
        (5, "exact"),
        (6, "exact"),
        (2, "replacement"),
    ]
    assert result.groups[0].shortfall == 0
    assert result.trace["priced_matches"] == 4
    assert result.trace["model_calls"] == 1
    steps = {s["name"]: s for s in result.trace["steps"]}
    assert steps["intent_refinement"]["cached"] and steps["intent_refinement"]["input_tokens"] == 0
    assert steps["candidate_judge"]["input_tokens"] == 11
    assert steps["candidate_judge"]["model_duration_ms"] == 5


def test_failures_and_unknown_candidates_preserve_keyless_results() -> None:
    parser, judge = AsyncMock(), AsyncMock()
    parser.parse.side_effect = ModelFailure()
    judge.judge.return_value = TaskAnswer(
        (Verdict(1, "exact"), Verdict(999, "exact")), USAGE, False
    )
    engine, _ = search(parser, judge)
    online = asyncio.run(engine.execute(QUERY, uuid4(), delivery="initial"))
    engine.tasks = None
    offline = asyncio.run(engine.execute(QUERY, uuid4(), delivery="initial"))
    assert online.groups == offline.groups and online.intent == offline.intent
    assert online.groups[0].shortfall == 4
    assert online.trace["model_calls"] == 2 and offline.trace["model_calls"] == 0
    reasons = [s.get("reason") for s in online.trace["steps"]]
    assert "provider_failure" in reasons and "ungrounded" in reasons


def test_baseline_and_confident_rules_do_not_call_tasks() -> None:
    parser, judge = AsyncMock(), AsyncMock()
    engine, _ = search(parser, judge, confidence=0.98)
    smart = asyncio.run(engine.execute(QUERY, uuid4(), delivery="initial"))
    baseline = asyncio.run(engine.execute(QUERY, uuid4(), engine="baseline", delivery="initial"))
    assert smart.trace["model_calls"] == baseline.trace["model_calls"] == 0
    parser.parse.assert_not_called()
    judge.judge.assert_not_called()


def test_programming_errors_surface() -> None:
    parser, judge = AsyncMock(), AsyncMock()
    parser.parse.side_effect = RuntimeError("broken parser")
    engine, _ = search(parser, judge)
    with pytest.raises(RuntimeError, match="broken parser"):
        asyncio.run(engine.execute(QUERY, uuid4(), delivery="initial"))


def test_intents_and_verdicts_use_matching_card_evidence() -> None:
    cards = (card(1), card(2))
    prior = Intent(normalized=QUERY)
    chosen = Intent(normalized="disk", family_id=1, confidence=0.8)
    accepted = grounded_intent(QUERY, prior, chosen, cards)
    assert accepted and accepted.vendor == "acme" and accepted.category_id == 20
    for invalid in (
        replace(chosen, vendor="elsewhere"),
        replace(chosen, category_id=555),
        replace(chosen, family_id=555),
        replace(chosen, normalized="disk 1.9"),
        replace(chosen, attributes=("2.1",)),
        replace(chosen, normalized="missing purpose"),
    ):
        assert grounded_intent(QUERY, prior, invalid, cards) is None
    assert grounded_intent("disk 2.1", prior, chosen, cards) is None
    assert grounded_verdicts("disk 2.1", cards, [(1, "exact")]) is None
    assert grounded_verdicts(QUERY, cards, [(1, "exact"), (1, "irrelevant")]) is None


def test_family_selection_protects_primary_and_replacement_rules() -> None:
    parser, judge = AsyncMock(), AsyncMock()
    parser.parse.return_value = TaskAnswer(
        Intent(normalized="disk backup", family_id=1), USAGE, True
    )
    engine, _ = search(parser, judge)
    result = asyncio.run(engine.execute(QUERY, uuid4(), delivery="initial"))
    assert result.intent.family_id == 1 and result.groups[0].products[0].family_id == 1
    assert result.groups[0].products[0].role == "exact"
    assert result.trace["model_calls"] == 0
    judge.judge.assert_not_called()


def test_rule_based_clarification_is_preserved() -> None:
    parser, judge = AsyncMock(), AsyncMock()
    engine, _ = search(parser, judge)
    for fid in (1, 2, 3):
        engine.catalog.families[fid] = replace(card(fid), product_type="hardware")
    result = asyncio.run(engine.execute("disk", uuid4()))
    assert result.ambiguous
    assert {g.label for g in result.groups} == {"hardware", "software"}
    assert result.trace["model_calls"] == 0
    parser.parse.assert_not_called()
    judge.judge.assert_not_called()


def test_refinement_preserves_known_catalog_constraints() -> None:
    cards = (card(1), replace(card(2), vendor="other", category_id=30))
    proposed = Intent(normalized="disk")
    prior = replace(proposed, vendor="acme", category_id=20, family_id=1)
    assert grounded_intent("disk", prior, proposed, cards) == prior
    assert grounded_intent("disk", prior, replace(proposed, vendor="other"), cards) is None
    assert grounded_intent("disk", prior, replace(proposed, category_id=30), cards) is None
    assert grounded_intent("disk", prior, replace(proposed, family_id=2), cards) is None
    assert (
        grounded_intent(
            "disk", replace(prior, family_id=None), replace(proposed, family_id=2), cards
        )
        is None
    )


def test_full_family_query_precedes_other_suggestions() -> None:
    engine, _ = search(AsyncMock(), AsyncMock())
    suggestions = Mock()
    suggestions.families.return_value = [2, 3]
    engine.suggestions = suggestions
    engine.infer = lambda query, _: Intent(normalized=query, family_id=1)
    products = asyncio.run(engine.suggest("disk бэкап 1 1", 2))
    assert [product.family_id for product in products] == [1, 2]


def test_literal_search_keeps_raw_query_and_skips_model_and_fill() -> None:
    parser, judge = AsyncMock(), AsyncMock()
    engine, _ = search(parser, judge)
    raw = Mock()
    raw.search.return_value = []
    engine.baseline = raw
    result = asyncio.run(engine.execute("rfcgthcrbq", uuid4(), literal=True))
    raw.search.assert_called_once_with("rfcgthcrbq", 24)
    assert result.intent.normalized == result.query
    assert result.corrected_query is None and result.trace["literal"]
    assert result.available_count == 0 and not result.blocks
    assert result.trace["model_mode"] == "rules" and result.trace["model_calls"] == 0
    parser.parse.assert_not_called()
    judge.judge.assert_not_called()


def test_license_constraints_verify_beyond_the_legacy_four_and_hold_unknown_apart() -> None:
    from app.domain.search import PlannedResults, RankedFamily, ResultGroup

    parser, judge = AsyncMock(), AsyncMock()
    engine, lexical = search(parser, judge)
    pool = tuple(RankedFamily(id=i, verdict="exact", score=6 - i) for i in range(1, 7))
    engine.assemble = lambda *args: PlannedResults(
        groups=(ResultGroup(label="results", families=pool[:4], candidates=pool),)
    )

    async def scenario() -> None:
        async with engine.uow() as tx:
            view = tx.view
            positions = await view.positions([1, 2, 3, 4, 5, 6])
            updated = [
                replace(
                    p,
                    name=f"{p.name} на 10 ПК" if p.id < 6 else p.name,
                    attributes={"Тип лицензии": ["Миграция" if p.id < 5 else "Базовая"]},
                )
                for p in positions
            ]
            await tx.catalog.add_positions(updated)
            await tx.commit()
        result = await engine.execute("disk backup на 10 ПК", uuid4(), log=False)
        assert [c.position_id for g in result.groups for c in g.products] == [5]
        assert result.available_count == 1
        assert result.groups[0].shortfall == 3
        (block,) = result.blocks
        assert block.kind == "unverified" and block.products[0].position_id == 6
        assert block.products[0].constraint_checks[-1].state == "unknown"

    asyncio.run(scenario())
    assert lexical.search.call_args.args[0] == "disk backup"
    parser.parse.assert_not_called()
    judge.judge.assert_not_called()
