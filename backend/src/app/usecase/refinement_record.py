from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from app.domain.inference import JsonSchema


@dataclass(frozen=True, slots=True)
class RefinementClaim:
    status: Literal["claimed", "pending", "expired", "terminal"]
    snapshot: JsonSchema
    deadline_at: datetime


@dataclass(frozen=True, slots=True)
class RecentSearch:
    search_id: UUID
    query: str
    created_at: datetime
    refinement_state: str
    revision: int
