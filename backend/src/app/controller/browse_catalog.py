from typing import Annotated, cast

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict

from app.controller.errors import ErrorResponse
from app.usecase.browse_catalog import BrowseCatalog, CatalogOrder


class CatalogCardSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    family_id: int
    name: str
    vendor: str
    category: str
    price_kopecks: int
    available: bool
    picture_url: str | None
    url: str
    price_varies: bool = False


class BrowsePageSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    total: int
    featured: list[CatalogCardSchema]
    personalized: bool
    items: list[CatalogCardSchema]


router = APIRouter(
    tags=["catalog"], responses={404: {"model": ErrorResponse}, 503: {"model": ErrorResponse}}
)


def catalog_service(request: Request) -> BrowseCatalog:
    catalog = cast(BrowseCatalog | None, request.app.state.browse_catalog)
    if catalog is None:
        raise HTTPException(503)
    return catalog


@router.get("/catalog")
async def browse_catalog(
    request: Request,
    order: CatalogOrder = "catalog",
    customer_id: Annotated[int | None, Query(gt=0)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=48)] = 16,
) -> BrowsePageSchema:
    return BrowsePageSchema.model_validate(
        catalog_service(request).execute(offset, limit, order, customer_id)
    )
