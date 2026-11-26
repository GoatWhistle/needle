from typing import Annotated, cast

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict

from app.controller.errors import ErrorResponse
from app.usecase.family_variants import FamilyVariants


class FacetSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    values: list[str]
    counts: dict[str, int]


class VariantSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    price: float | None
    url: str | None
    attributes: dict[str, str]


class VariantPageSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    total: int
    facets: list[FacetSchema]
    positions: list[VariantSchema]
    common_prefix: str


router = APIRouter(
    tags=["catalog"], responses={503: {"model": ErrorResponse}, 404: {"model": ErrorResponse}}
)


@router.get("/families/{family_id}/positions")
async def family_positions(
    family_id: int,
    request: Request,
    attribute: Annotated[str | None, Query(min_length=1)] = None,
    value: Annotated[str | None, Query(min_length=1)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> VariantPageSchema:
    if (attribute is None) != (value is None):
        raise RequestValidationError(
            [
                {
                    "loc": ("query", "attribute" if attribute is None else "value"),
                    "msg": "Provide both attribute and value",
                    "type": "missing",
                }
            ]
        )
    service = cast(FamilyVariants | None, request.app.state.family_variants)
    if service is None:
        raise HTTPException(503)
    page = await service.execute(family_id, attribute, value, limit, offset)
    if page is None:
        raise HTTPException(404)
    return VariantPageSchema.model_validate(page)
