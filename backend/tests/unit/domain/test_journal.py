from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.domain.journal import Outcome, failure, reformulations


def test_reformulation_requires_a_changed_query_in_the_same_session() -> None:
    first = Outcome(uuid4(), "пакет", "пакет", 4, True, False, datetime.now(UTC), True)
    revised = replace(
        first, normalized="office", created_at=first.created_at + timedelta(seconds=60)
    )
    later = replace(first, created_at=revised.created_at + timedelta(seconds=61))
    assert reformulations([later, revised, first, replace(first, session=uuid4())]) == 1
    assert not failure(first)
    assert failure(replace(first, shown=False))
    assert failure(replace(first, available_count=3))
    assert failure(replace(first, clicked=False))
