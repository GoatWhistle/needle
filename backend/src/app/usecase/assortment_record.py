from dataclasses import dataclass
from datetime import datetime
from typing import Literal

type GapOutcome = Literal["present", "absent_in_feed", "insufficient_data"]


@dataclass(frozen=True, slots=True, kw_only=True)
class GapDecision:
    group_key: str
    synthetic: bool
    outcome: GapOutcome
    basis: str
    family_id: int | None
    decided_at: datetime
    queries: list[str]
    first_search_at: datetime
    last_search_at: datetime
    sessions: int
    searches: int
