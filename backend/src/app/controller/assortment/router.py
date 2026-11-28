from typing import Annotated, cast

from fastapi import APIRouter, HTTPException, Query, Request, Response

from app.controller.assortment.export import gaps_csv
from app.controller.assortment.schema import (
    DecisionInput,
    FailureGroupSchema,
    FamilyChoiceSchema,
    GapDecisionSchema,
)
from app.controller.errors import ErrorResponse
from app.usecase.assortment import ReviewAssortment

router = APIRouter(tags=["assortment"], responses={503: {"model": ErrorResponse}})
group_errors: dict[int | str, dict[str, object]] = {404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}}

GroupKey = Annotated[str, Query(min_length=1, max_length=512)]
Days = Annotated[int, Query(ge=1, le=365)]


def service_for(request: Request) -> ReviewAssortment:
    service = cast(ReviewAssortment | None, request.app.state.assortment)
    if service is None:
        raise HTTPException(503)
    return service


@router.get("/failure-groups/detail", responses=group_errors)
async def group_detail(
    request: Request, group_key: GroupKey, synthetic: bool = False, days: Days = 7
) -> FailureGroupSchema:
    result = await service_for(request).detail(group_key, synthetic=synthetic, days=days)
    return FailureGroupSchema.model_validate(result)


@router.post("/failure-groups/decision", responses=group_errors)
async def record_decision(
    request: Request,
    body: DecisionInput,
    group_key: GroupKey,
    synthetic: bool = False,
    days: Days = 7,
) -> GapDecisionSchema:
    result = await service_for(request).record(
        group_key,
        synthetic=synthetic,
        days=days,
        outcome=body.outcome,
        basis=body.basis,
        family_id=body.family_id,
    )
    return GapDecisionSchema.model_validate(result)


@router.get("/assortment-gaps/families")
async def catalog_families(
    request: Request, q: Annotated[str, Query(max_length=256)] = ""
) -> list[FamilyChoiceSchema]:
    return [FamilyChoiceSchema.model_validate(f) for f in service_for(request).catalog.families(q)]


@router.get("/assortment-gaps")
async def confirmed_gaps(request: Request, synthetic: bool = False) -> list[GapDecisionSchema]:
    decisions = await service_for(request).confirmed(synthetic)
    return [GapDecisionSchema.model_validate(d) for d in decisions]


@router.get(
    "/assortment-gaps/export",
    responses={200: {"content": {"text/csv": {"schema": {"type": "string"}}}}},
    response_class=Response,
)
async def export_gaps(request: Request, synthetic: bool = False) -> Response:
    decisions = await service_for(request).confirmed(synthetic)
    return Response(
        gaps_csv(decisions),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="assortment-gaps.csv"'},
    )
