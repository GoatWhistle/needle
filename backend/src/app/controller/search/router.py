from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal, cast
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request, Response

from app.controller.errors import ErrorResponse
from app.controller.search.schema import (
    DiagnosticSearchResponse,
    InteractionInput,
    MetricsResponse,
    ProductSchema,
    ProfileSchema,
    QueryCountSchema,
    SearchAlternativeSchema,
    SearchInput,
    SearchResponse,
    ShopperMetricsResponse,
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
    )
    return SearchResponse.model_validate(result)


@router.get("/store/preview", responses={404: {"model": ErrorResponse}})
async def store_preview(
    request: Request,
    q: Annotated[str, Query(min_length=1, max_length=256, pattern=r"\S")],
    customer_id: Annotated[int | None, Query(gt=0)] = None,
) -> SearchResponse:
    result = await search_service(request).execute(
        q, uuid4(), customer_id=customer_id, log=False, use_model=False
    )
    return SearchResponse.model_validate(result)


@router.post("/evaluation/search", responses={404: {"model": ErrorResponse}})
async def evaluate(body: SearchInput, request: Request) -> DiagnosticSearchResponse:
    result = await search_service(request).execute(
        body.query,
        body.session_id or uuid4(),
        customer_id=body.customer_id,
        engine=body.engine,
        log=False,
        use_model=body.use_model,
        literal=body.literal,
    )
    return DiagnosticSearchResponse.model_validate(result)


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
) -> list[ProductSchema]:
    return [
        ProductSchema.model_validate(p) for p in await search_service(request).suggest(q, limit)
    ]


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
    result = await activity_service(request).metrics(
        datetime.now(UTC) - timedelta(days=days), synthetic, engine
    )
    return MetricsResponse.model_validate(result)


@router.get("/store/metrics")
async def shopper_metrics(request: Request) -> ShopperMetricsResponse:
    result = await activity_service(request).metrics(
        datetime.now(UTC) - timedelta(days=30), True, "smart"
    )
    return ShopperMetricsResponse(
        searches=result.searches,
        failed=result.failed,
        reformulations=result.reformulations,
        reformulation_examples=result.reformulation_examples,
        top_queries=[QueryCountSchema.model_validate(q) for q in result.top_queries],
        failed_queries=[
            QueryCountSchema(query=c.query, count=c.count)
            for c in result.measurements.clusters[:10]
        ],
    )
