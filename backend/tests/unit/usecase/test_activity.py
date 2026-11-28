from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from app.usecase.activity_measurements import measurements
from app.usecase.dto import SearchRecord
from app.usecase.failure_observations import search_outcome


def test_a_recommendation_block_does_not_fill_an_empty_search() -> None:
    record = SearchRecord(
        id=uuid4(),
        session_id=uuid4(),
        customer_id=None,
        engine="smart",
        query="test",
        normalized="test",
        intent={},
        shown_family_ids=[123],
        available_count=0,
        trace={"top_four": [{"products": []}]},
        synthetic=False,
        created_at=datetime.now(UTC),
    )
    assert not search_outcome(record).shown
    assert search_outcome(replace(record, trace={})).shown


def test_traffic_measurements_keep_unrecorded_cost_and_known_absence_distinct() -> None:
    row = SearchRecord(
        id=uuid4(),
        session_id=uuid4(),
        customer_id=None,
        engine="smart",
        query="absent",
        normalized="absent",
        intent={"scopes": [{"id": "cad", "missing_name": "absent"}]},
        shown_family_ids=[],
        available_count=0,
        trace={"traffic_case": "edge", "model_calls": 0, "duration_ms": 10},
        synthetic=True,
        created_at=datetime.now(UTC),
    )
    historic = replace(
        row, query="historical", intent={}, trace={"traffic_case": "edge"}
    )
    cohort = measurements([row, historic], [row, historic], {})
    assert (cohort.absent_searches, cohort.latency_measured, cohort.p95_ms) == (1, 1, 10)
    assert cohort.cost_measured == 1 and cohort.cost_per_thousand_rub is None
    assert {c.absent for c in cohort.clusters} == {True, False}
    assert measurements([row], [], {}).cost_per_thousand_rub == 0
