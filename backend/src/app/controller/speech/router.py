from typing import cast

from fastapi import APIRouter, Request

from app.controller.errors import ErrorResponse
from app.controller.speech.multipart import read_audio
from app.controller.speech.schema import (
    AUDIO_MULTIPART,
    SpeechStatusResponse,
    TranscribedQueryResponse,
)
from app.domain.spoken_query import MAX_AUDIO_SECONDS
from app.usecase.transcribe_query import TranscribeQuery

router = APIRouter(tags=["speech"])


def transcribe_service(request: Request) -> TranscribeQuery:
    return cast(TranscribeQuery, request.app.state.transcribe_query)


@router.get("/speech/status")
async def speech_status(request: Request) -> SpeechStatusResponse:
    status = await transcribe_service(request).status()
    return SpeechStatusResponse(
        available=status.available, model=status.model, max_seconds=MAX_AUDIO_SECONDS
    )


@router.post(
    "/speech/transcriptions",
    openapi_extra=AUDIO_MULTIPART,
    responses={
        413: {"model": ErrorResponse, "description": "Audio exceeds 1 MiB"},
        415: {"model": ErrorResponse, "description": "Unsupported or unreadable audio"},
        422: {"model": ErrorResponse, "description": "Invalid upload, too long, or no speech"},
        503: {"model": ErrorResponse, "description": "Speech recognition is unavailable"},
        504: {"model": ErrorResponse, "description": "Speech recognition timed out"},
    },
)
async def transcribe_query(request: Request) -> TranscribedQueryResponse:
    audio, content_type = await read_audio(request)
    result = await transcribe_service(request).execute(audio, content_type)
    return TranscribedQueryResponse.model_validate(result)
