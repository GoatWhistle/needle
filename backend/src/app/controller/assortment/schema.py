from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.usecase.assortment_catalog import SuggestionReason
from app.usecase.assortment_record import GapOutcome


class AssortmentSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class GapDecisionSchema(AssortmentSchema):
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


class DecisionInput(BaseModel):
    outcome: GapOutcome
    basis: str = Field(min_length=1, max_length=500)
    family_id: int | None = None


class FollowUpSchema(AssortmentSchema):
    from_query: str
    query: str
    clicked_family_id: int | None
    clicked_family_name: str | None
    created_at: datetime


class CatalogSuggestionSchema(AssortmentSchema):
    outcome: GapOutcome
    reason: SuggestionReason
    scope: str | None
    name: str | None
    family_id: int | None


class FailureGroupSchema(AssortmentSchema):
    group_key: str
    queries: dict[str, int]
    first_search_at: datetime
    last_search_at: datetime
    sessions: int
    searches: int
    followups: list[FollowUpSchema]
    suggestion: CatalogSuggestionSchema
    decision: GapDecisionSchema | None


class FamilyChoiceSchema(AssortmentSchema):
    id: int
    name: str
    vendor: str
