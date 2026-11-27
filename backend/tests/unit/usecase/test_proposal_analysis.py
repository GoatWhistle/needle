import asyncio
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest

from app.domain.errors import ModelFailure
from app.domain.inference import JsonSchema, Usage
from app.domain.search import SearchCatalog, SearchFamily
from app.domain.search_alias import SearchAlias
from app.repository.memory.uow import MemoryStore
from app.usecase.analysis import AnalysisSummary, RunAnalysis
from app.usecase.dto import SearchRecord, Synonym
from app.usecase.interface.tasks import Diagnosis, TaskAnswer
from app.usecase.review_proposal import ProposalConflict, ProposalNotFound, ReviewProposal


@dataclass
class Cards:
    catalog: SearchCatalog


FAMILY = SearchFamily(
    id=3,
    name="Scanner",
    vendor="vendor",
    vendor_name="Vendor",
    category_id=1,
    category="Security",
    product_type="software",
    description="",
    variant_count=1,
    available_count=1,
    popularity=0,
    margin=0,
)
CARDS = Cards(SearchCatalog({3: FAMILY, 4: replace(FAMILY, id=4)}, {}))


def record(
    query: str,
    session: UUID,
    seconds: int,
    target: int | None = None,
    role: str = "exact",
    synthetic: bool = True,
) -> SearchRecord:
    return SearchRecord(
        id=uuid4(),
        session_id=session,
        customer_id=None,
        engine="smart",
        query=query,
        normalized=query.lower(),
        intent={},
        shown_family_ids=[target] if target else [],
        available_count=int(target is not None),
        trace={
            "top_four": [{"products": [{"family_id": target, "role": role}] if target else []}],
            "has_priced_match": target is not None and role in ("exact", "replacement"),
        },
        clicked_family_id=target,
        synthetic=synthetic,
        created_at=datetime.now(UTC) - timedelta(hours=1) + timedelta(seconds=seconds),
    )


class Gate:
    def __init__(self) -> None:
        self.calls = 0
        self.evidence: JsonSchema | None = {"dictionary_revision": 0, "checked": 58}

    async def evaluate(self, alias: SearchAlias, queries: tuple[str, ...]) -> JsonSchema | None:
        self.calls += 1
        assert alias.key == "skaner vs" and alias.family_id == 3
        assert queries == ("skaner-vs",)
        await asyncio.sleep(0)
        return self.evidence


def fixture() -> tuple[MemoryStore, Gate]:
    store = MemoryStore()
    for _ in range(3):
        session = uuid4()
        for r in (record("skaner-vs", session, 0), record("сканер-вс", session, 10, 3)):
            store.state.journal.records[r.id] = r
    return store, Gate()


def test_positive_gate_and_observed_followups_required() -> None:
    store, gate = fixture()
    analyst = AsyncMock()
    analyst.analyze.return_value = TaskAnswer(
        Diagnosis("not_found", "skaner-vs", 3), Usage("fixture"), False
    )
    run = RunAnalysis(store.transaction, CARDS, gate, analyst)
    gate.evidence = None
    unchecked = asyncio.run(run.execute(True, 7))
    assert (unchecked.clusters, unchecked.checked, unchecked.created) == (1, 1, 0)
    assert unchecked.steps[0]["mode"] == "live" and not unchecked.steps[0]["verified"]
    gate.evidence = {"dictionary_revision": 0, "checked": 58}
    checked = asyncio.run(run.execute(True, 7))
    assert (checked.clusters, checked.checked, checked.created) == (1, 1, 1)
    assert checked.steps[0]["verified"]
    assert asyncio.run(run.execute(True, 7)) == AnalysisSummary(1, 0, 0)
    replay = asyncio.run(run.execute(True, 7, use_model=False, recheck_pending=True))
    assert (replay.checked, replay.created) == (1, 0)
    assert replay.steps[0]["mode"] == "rules" and replay.steps[0]["verified"]
    assert asyncio.run(run.execute(False, 7)) == AnalysisSummary(0, 0, 0)
    q = store.state.proposals.proposals[1]
    assert q.synthetic and q.search_count == 3 and q.evidence["query_counts"] == {"skaner-vs": 3}
    assert len(q.evidence["observations"]) == 3 and q.evidence["target_name"] == "Scanner"
    assert q.evidence["diagnosis"]["model"] == "fixture"
    assert q.evidence["checked"] == 58


@pytest.mark.parametrize(
    "reason", ["source", "engine", "ambiguous", "time", "role", "session", "legacy"]
)
def test_unproved_targets_never_reach_gate(reason: str) -> None:
    store = MemoryStore()
    session = uuid4()
    first, second = record("skaner-vs", session, 0), record("correct", session, 10, 3)
    if reason == "source":
        second = replace(second, synthetic=False)
    if reason == "engine":
        second = replace(second, engine="baseline")
    if reason == "time":
        second = replace(second, created_at=first.created_at + timedelta(seconds=61))
    if reason == "role":
        second = record("correct", session, 10, 3, "complement")
    if reason == "session":
        second = replace(second, session_id=uuid4())
    if reason == "legacy":
        second = replace(second, trace={})
    if reason == "ambiguous":
        other = uuid4()
        for r in (record("skaner-vs", other, 0), record("other", other, 10, 4)):
            store.state.journal.records[r.id] = r
    for r in (first, second):
        store.state.journal.records[r.id] = r
    summary = asyncio.run(RunAnalysis(store.transaction, CARDS, Gate()).execute(True, 7))
    assert summary.checked == summary.created == 0


def test_concurrent_run_review_and_conflicting_actions_are_idempotent() -> None:
    async def scenario() -> None:
        store, gate = fixture()
        analyst = AsyncMock()
        analyst.analyze.side_effect = ModelFailure()
        run = RunAnalysis(store.transaction, CARDS, gate, analyst)
        results = await asyncio.gather(run.execute(True, 7), run.execute(True, 7))
        assert sum(r.created for r in results) == 1
        review = ReviewProposal(store.transaction, gate)
        pending = await review.pending(True)
        assert len(pending) == 1 and not await review.pending(False)
        assert pending[0].evidence["diagnosis"]["source"] == "observed_reformulation"
        with pytest.raises(ProposalNotFound):
            await review.execute(1234, True)
        gate.evidence = {"dictionary_revision": 1}
        with pytest.raises(ProposalConflict):
            await review.execute(1, True)
        assert not store.state.lexicon.accepted
        gate.evidence = {"dictionary_revision": 0}
        left, right = await asyncio.gather(review.execute(1, True), review.execute(1, True))
        assert left == right and left.status == "accepted"
        assert left.evidence["review"] == gate.evidence
        assert store.state.lexicon.accepted == {"skaner vs": 3}
        assert not await review.pending(True)
        with pytest.raises(ProposalConflict):
            await review.execute(1, False)

    asyncio.run(scenario())


def test_reject_and_existing_dictionary_entry_remain_intact() -> None:
    async def scenario() -> None:
        store, gate = fixture()
        await RunAnalysis(store.transaction, CARDS, gate).execute(True, 7)
        review = ReviewProposal(store.transaction, gate)
        original = Synonym(text="skaner-vs", normalized="skaner vs", category=1)
        store.state.lexicon.terms[original.normalized] = original
        with pytest.raises(ProposalConflict):
            await review.execute(1, True)
        assert store.state.lexicon.terms["skaner vs"] == original
        gate.evidence = None
        assert (await review.execute(1, False)).status == "rejected"
        assert (await review.execute(1, False)).status == "rejected"
        assert not store.state.lexicon.accepted
        with pytest.raises(ProposalConflict):
            await review.execute(1, True)

    asyncio.run(scenario())


def test_no_click_checks_search_candidates_and_persists_each_verdict() -> None:
    store = MemoryStore()
    failed = record("skaner-vs", uuid4(), 0)
    store.state.journal.records[failed.id] = failed
    probe = AsyncMock()
    probe.candidates.return_value = (3, 4)
    probe.inspect_candidate.side_effect = [
        {"verified": False, "regressions": ["edge"], "sample_size": 64},
        {
            "verified": True,
            "cluster": {"before": 0, "after": 1},
            "regressions": [],
            "sample_size": 64,
        },
    ]
    run = RunAnalysis(store.transaction, CARDS, Gate(), probe=lambda: probe)
    result = asyncio.run(run.execute(True, 7, use_model=False))
    assert result.checked == 2 and result.created == 1
    assert store.state.proposals.proposals[1].family_id == 4
    attempts = asyncio.run(store.state.proposals.attempts(True))
    assert {a["family_id"] for a in attempts} == {3, 4}
    assert {a["verdict"] for a in attempts} == {"selected", "rejected"}
