from typing import TYPE_CHECKING, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field

from app.controller.errors import ErrorResponse
from app.domain.inference import JsonSchema

if TYPE_CHECKING:
    from app.usecase.analysis import RunAnalysis
    from app.usecase.review_proposal import ReviewProposal


router = APIRouter(tags=["analysis"], responses={503: {"model": ErrorResponse}})


class AnalysisInput(BaseModel):
    cluster_key: str | None = Field(default=None, min_length=1, max_length=256)
    use_model: bool = True
    synthetic: bool = False
    days: int = Field(default=7, ge=1, le=365)


class AnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    clusters: int
    checked: int
    created: int
    steps: list[JsonSchema] = Field(default_factory=list)


class ReviewInput(BaseModel):
    decision: Literal["accept", "reject"]


class PairedMeasure(BaseModel):
    model_config = ConfigDict(extra="allow")
    before: int
    after: int
    total: int


class ProposalEvidence(BaseModel):
    model_config = ConfigDict(extra="allow")
    sample_size: int | None = None
    target_name: str | None = None
    cluster: PairedMeasure | None = None
    reference_first: PairedMeasure | None = None
    acceptable_slots: PairedMeasure | None = None


class ProposalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kind: str
    cause: str
    status: str
    synthetic: bool
    queries: list[str]
    search_count: int
    synonym_text: str | None
    family_id: int | None
    gap_description: str | None
    evidence: ProposalEvidence


@router.post("/analysis")
async def analyze(body: AnalysisInput, request: Request) -> AnalysisResponse:
    service: RunAnalysis | None = request.app.state.analysis
    if service is None:
        raise HTTPException(503)
    summary = await service.execute(
        synthetic=body.synthetic,
        days=body.days,
        use_model=body.use_model,
        recheck_pending=True,
        cluster_key=body.cluster_key,
    )
    return AnalysisResponse.model_validate(summary)


@router.get("/analysis/attempts")
async def attempts(request: Request, synthetic: bool = False) -> list[JsonSchema]:
    service: ReviewProposal | None = request.app.state.review
    if service is None:
        raise HTTPException(503)
    return await service.attempts(synthetic)


@router.get("/proposals")
async def proposals(request: Request, synthetic: bool = False) -> list[ProposalResponse]:
    service: ReviewProposal | None = request.app.state.review
    if service is None:
        raise HTTPException(503)
    return [ProposalResponse.model_validate(p) for p in await service.pending(synthetic=synthetic)]


@router.post(
    "/proposals/{proposal_id}/review",
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
)
async def review(proposal_id: int, body: ReviewInput, request: Request) -> ProposalResponse:
    service: ReviewProposal | None = request.app.state.review
    if service is None:
        raise HTTPException(503)
    result = await service.execute(proposal_id, accept=body.decision == "accept")
    return ProposalResponse.model_validate(result)
