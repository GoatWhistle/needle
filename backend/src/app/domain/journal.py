from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Outcome:
    session: UUID
    query: str
    normalized: str
    available_count: int
    clicked: bool
    ordered: bool
    created_at: datetime
    shown: bool
    priced_matches: int | None
    has_priced_match: bool | None = None


def failure(outcome: Outcome) -> bool | None:
    if not outcome.clicked or not outcome.shown or outcome.available_count == 0:
        return True
    if outcome.has_priced_match is not None:
        return not outcome.has_priced_match
    if outcome.priced_matches is None:
        return None
    return outcome.priced_matches == 0


def shortfall(outcome: Outcome) -> bool | None:
    if outcome.available_count < 4:
        return True
    if outcome.priced_matches is None:
        return None
    return outcome.priced_matches < 4


def reformulations(outcomes: Sequence[Outcome]) -> int:
    last: dict[UUID, Outcome] = {}
    count = 0
    for outcome in sorted(outcomes, key=lambda row: row.created_at):
        previous = last.get(outcome.session)
        if previous is not None and previous.normalized != outcome.normalized:
            count += (outcome.created_at - previous.created_at).total_seconds() <= 60
        last[outcome.session] = outcome
    return count
