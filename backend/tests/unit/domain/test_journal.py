from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.domain.journal import Outcome, failure, reformulations, shortfall


def test_reformulation_requires_a_changed_query_in_the_same_session() -> None:
    first = Outcome(uuid4(), "пакет", "пакет", 4, True, False, datetime.now(UTC), True, 4)
    revised = replace(
        first, normalized="office", created_at=first.created_at + timedelta(seconds=60)
    )
    later = replace(first, created_at=revised.created_at + timedelta(seconds=61))
    assert reformulations([later, revised, first, replace(first, session=uuid4())]) == 1
    assert not failure(first)
    assert failure(replace(first, shown=False))
    assert not failure(replace(first, available_count=1, priced_matches=1))
    assert failure(replace(first, priced_matches=0))
    assert failure(replace(first, priced_matches=None)) is None
    assert failure(replace(first, clicked=False))


def test_no_click_and_match_shortfall_are_separate_signals() -> None:
    seen = Outcome(uuid4(), "example", "example", 4, True, False, datetime.now(UTC), True, 1)
    assert shortfall(seen)
    assert not failure(seen)
    assert failure(replace(seen, priced_matches=0))
    later_group = replace(seen, priced_matches=0, has_priced_match=True)
    assert not failure(later_group)
    assert shortfall(later_group)
    full = replace(seen, priced_matches=4, clicked=False)
    assert failure(full)
    assert not shortfall(full)


def test_legacy_rows_only_count_when_the_result_can_be_determined() -> None:
    seen = Outcome(uuid4(), "example", "example", 4, True, False, datetime.now(UTC), True, None)
    assert shortfall(seen) is None
    assert failure(seen) is None
    assert shortfall(replace(seen, available_count=2))
    assert failure(replace(seen, clicked=False))
    assert failure(replace(seen, available_count=0))
