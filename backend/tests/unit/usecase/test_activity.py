from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from app.usecase.activity import search_outcome
from app.usecase.dto import SearchRecord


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
