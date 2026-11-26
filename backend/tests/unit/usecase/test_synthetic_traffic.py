import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import pytest

from app.domain.search import Intent
from app.repository.memory.activity import MemoryJournal
from app.repository.memory.uow import MemoryStore
from app.simulate_traffic import scenarios
from app.usecase.dto import SearchRecord
from app.usecase.search_results import FillRole, Group, Product, SearchResult
from app.usecase.synthetic_traffic import (
    ENGINES,
    Formulation,
    SimulateTraffic,
    Visit,
    click,
    events,
)

VISITS = [
    Visit(
        "s", (Formulation("v", "alias", frozenset({2})), Formulation("o", "name", frozenset({2})))
    )
]


def product(fid: int, role: FillRole | None) -> Product:
    return Product(
        family_id=fid,
        name="Family",
        vendor="Vendor",
        vendor_slug="vendor",
        category_id=1,
        category="Cat",
        product_type="software",
        position_id=fid,
        position_name="Offer",
        attributes={},
        price_kopecks=10,
        old_price_kopecks=0,
        available=True,
        url="",
        picture_url=None,
        variant_count=1,
        verdict="exact",
        role=role,
    )


def result(query: str, session: UUID, engine: str) -> SearchResult:
    displayed = [product(2, None if engine == "baseline" else "exact")] if query == "name" else []
    return SearchResult(
        search_id=uuid4(),
        session_id=session,
        query=query,
        engine=engine,
        intent=Intent(normalized=query),
        ambiguous=False,
        first_category=None,
        category_vendor=None,
        groups=[
            Group(
                label="results", category_id=None, products=displayed, shortfall=4 - len(displayed)
            )
        ],
        blocks=[],
        available_count=len(displayed),
        trace={"priced_matches": len(displayed), "model_calls": 0},
    )


def simulator(store: MemoryStore) -> SimulateTraffic:
    async def execute(
        query: str, session: UUID, *, engine: str, synthetic: bool, log: bool
    ) -> SearchResult:
        assert synthetic and not log
        await asyncio.sleep(0)
        return result(query, session, engine)

    engine = Mock(tasks=None, execute=AsyncMock(side_effect=execute))
    return SimulateTraffic(engine, store.transaction)


def test_no_click_for_complements_unpriced_or_unacceptable_results() -> None:
    r = result("name", uuid4(), "smart")
    p = product(2, "replacement")
    for invalid in (
        product(2, "complement"),
        product(2, "unpriced"),
        replace(p, available=False),
        replace(p, price_kopecks=0),
        replace(p, family_id=3),
    ):
        g = replace(r.groups[0], products=[invalid])
        assert click(replace(r, groups=[g]), frozenset({2})) is None
    assert click(replace(r, groups=[replace(r.groups[0], products=[p])]), frozenset({2})) == 2


def test_racing_replays_commit_once_and_leave_live_events_intact() -> None:
    store = MemoryStore()
    live = result("live", uuid4(), "smart").record(datetime.now(UTC), synthetic=False)
    store.state.journal.records[live.id] = live
    sim = simulator(store)

    async def race() -> None:
        first, second = await asyncio.gather(
            sim.execute("demo", VISITS), sim.execute("demo", VISITS)
        )
        assert {first[0], second[0]} == {True, False}
        assert first[1] == second[1]
        for group in first[1].values():
            assert (
                group.sessions,
                group.searches,
                group.clicks,
                group.failures,
                group.reformulations,
                group.failed_then_clicked,
            ) == (1, 2, 1, 1, 1, 1)
        before = dict(store.state.journal.records)
        assert await sim.execute("demo", VISITS) == (False, first[1])
        assert store.state.journal.records == before
        assert (await sim.execute("new-demo", VISITS))[0]

    asyncio.run(race())
    assert len(store.state.journal.records) == 9
    assert store.state.journal.records[live.id] == live
    for engine in ENGINES:
        rows = [
            r
            for r in store.state.journal.records.values()
            if r.trace.get("synthetic_cohort") == "demo" and r.engine == engine
        ]
        assert len(rows) == 2 and rows[0].session_id == rows[1].session_id
        assert (rows[1].created_at - rows[0].created_at).total_seconds() == 15
        assert rows[0].clicked_family_id is None and rows[1].clicked_family_id == 2
        assert all(r.synthetic for r in rows)


def test_failed_insert_rolls_back_complete_cohort_and_retry_works(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = MemoryStore()
    sim = simulator(store)
    append = MemoryJournal.append

    async def interrupted(journal: MemoryJournal, row: SearchRecord) -> None:
        if row.query == "name":
            raise RuntimeError("interrupted")
        await append(journal, row)

    with monkeypatch.context() as patched:
        patched.setattr(MemoryJournal, "append", interrupted)
        with pytest.raises(RuntimeError, match="interrupted"):
            asyncio.run(sim.execute("demo", VISITS))
    assert not store.state.catalog.revisions and not store.state.journal.records
    assert asyncio.run(sim.execute("demo", VISITS))[0]
    with pytest.raises(ValueError, match="differs"):
        asyncio.run(sim.execute("demo", [Visit("s", (Formulation("v", "other", frozenset()),))]))


def test_frozen_queries_and_demo_reformulations_are_paired_across_engines() -> None:
    source = Path(__file__).resolve().parents[3] / "benchmarks/eval-set-v1.json"
    plan = events("demo", scenarios(source))
    by_engine = [[e for e in plan if e.engine == engine] for engine in ENGINES]
    assert [(e.step, e.offset) for e in by_engine[0]] == [(e.step, e.offset) for e in by_engine[1]]
    assert len(by_engine[0]) == 72 and len({e.id for e in plan}) == 144
    assert sum(e.step.query == "skaner-vs" for e in by_engine[0]) == 3
