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


def failure(outcome: Outcome) -> bool:
    return not outcome.shown or outcome.available_count < 4 or not outcome.clicked


def reformulations(outcomes: Sequence[Outcome]) -> int:
    last: dict[UUID, Outcome] = {}
    count = 0
    for outcome in sorted(outcomes, key=lambda row: row.created_at):
        previous = last.get(outcome.session)
        if previous is not None and previous.normalized != outcome.normalized:
            count += (outcome.created_at - previous.created_at).total_seconds() <= 60
        last[outcome.session] = outcome
    return count
