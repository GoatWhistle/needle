from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal, cast
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request, Response

from app.controller.browse_catalog import CatalogCardSchema, catalog_service
from app.controller.errors import ErrorResponse
from app.controller.search.schema import (
    InteractionInput,
    MetricsResponse,
    ProfileSchema,
    SearchAlternativeSchema,
    SearchInput,
    SearchResponse,
    SuggestionSchema,
)
from app.domain.inference import JsonSchema
from app.usecase.activity import SearchActivity
from app.usecase.search import Search
from app.usecase.search_alternatives import SearchAlternatives

router = APIRouter(tags=["catalog"], responses={503: {"model": ErrorResponse}})


def search_service(request: Request) -> Search:
    if (engine := request.app.state.search) is None:
        raise HTTPException(503)
    return cast(Search, engine)


def activity_service(request: Request) -> SearchActivity:
    if (activity := request.app.state.activity) is None:
        raise HTTPException(503)
    return cast(SearchActivity, activity)


@router.get("/profiles")
async def profiles(request: Request) -> list[ProfileSchema]:
    return [ProfileSchema.model_validate(p) for p in await search_service(request).profiles()]


@router.post("/search", responses={404: {"model": ErrorResponse}})
async def search(body: SearchInput, request: Request) -> SearchResponse:
    result = await search_service(request).execute(
        body.query,
        body.session_id or uuid4(),
        customer_id=body.customer_id,
        engine=body.engine,
        use_model=body.use_model,
        literal=body.literal,
        delivery=body.delivery,
    )
    return SearchResponse.model_validate(result)


@router.post("/evaluation/search", responses={404: {"model": ErrorResponse}})
async def evaluate(body: SearchInput, request: Request) -> SearchResponse:
    result = await search_service(request).execute(
        body.query,
        body.session_id or uuid4(),
        customer_id=body.customer_id,
        engine=body.engine,
        log=False,
        use_model=body.use_model,
        literal=body.literal,
        delivery=body.delivery,
    )
    return SearchResponse.model_validate(result)


@router.get("/search/alternatives", responses={404: {"model": ErrorResponse}})
async def alternatives(
    request: Request,
    q: Annotated[str, Query(min_length=1, max_length=256, pattern=r"\S")],
    customer_id: Annotated[int | None, Query(gt=0)] = None,
) -> list[SearchAlternativeSchema]:
    service = SearchAlternatives(search_service(request))
    return [
        SearchAlternativeSchema.model_validate(item)
        for item in await service.execute(q, customer_id)
    ]


@router.get("/suggest")
async def suggest(
    request: Request,
    q: Annotated[str, Query(min_length=1, max_length=256)],
    limit: Annotated[int, Query(ge=1, le=12)] = 6,
) -> list[SuggestionSchema]:
    products = await search_service(request).suggest(q, limit)
    offers = catalog_service(request).by_family
    suggestions = []
    for product in products:
        schema = SuggestionSchema.model_validate(product)
        if offer := offers.get(product.family_id):
            schema.storefront = CatalogCardSchema.model_validate(offer)
        suggestions.append(schema)
    return suggestions


@router.get("/search/{search_id}/trace", responses={404: {"model": ErrorResponse}})
async def trace(request: Request, search_id: UUID) -> JsonSchema:
    return (await activity_service(request).get(search_id)).trace


@router.post(
    "/search/{search_id}/interaction", status_code=204, responses={404: {"model": ErrorResponse}}
)
async def interact(request: Request, search_id: UUID, body: InteractionInput) -> Response:
    await activity_service(request).record(search_id, body.family_id, body.action == "order")
    return Response(status_code=204)


@router.get("/metrics")
async def metrics(
    request: Request,
    days: Annotated[int, Query(ge=1, le=365)] = 7,
    synthetic: bool = False,
    engine: Literal["smart", "baseline"] = "smart",
) -> MetricsResponse:
    end = datetime.now(UTC)
    result = await activity_service(request).metrics(
        end - timedelta(days=days), synthetic, engine, end=end
    )
    return MetricsResponse.model_validate(result)
