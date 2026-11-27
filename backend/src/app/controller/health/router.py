from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    status: Literal["ok"]


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


class ModelStatus(BaseModel):
    mode: Literal["live", "cache_only", "rules"]


@router.get("/model-status")
async def model_status(request: Request) -> ModelStatus:
    return ModelStatus(mode=request.app.state.model_mode)
