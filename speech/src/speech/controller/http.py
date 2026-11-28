from collections.abc import Callable
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from speech.domain.audio_limits import (
    AudioError,
    AudioErrorCode,
    AudioType,
    parse_content_type,
    validate_audio_size,
)
from speech.usecase.transcribe import Transcribe

ERROR_STATUS = {
    AudioErrorCode.UNSUPPORTED: 415,
    AudioErrorCode.TOO_LARGE: 413,
    AudioErrorCode.TOO_LONG: 422,
    AudioErrorCode.UNREADABLE: 422,
}


class HealthResponse(BaseModel):
    status: Literal["loading", "ready"]
    model: str
    head: str


class TranscriptionResponse(BaseModel):
    text: str
    duration_ms: int
    decode_ms: int
    model: str
    head: str


class ErrorResponse(BaseModel):
    code: AudioErrorCode | Literal["model_loading"]


def failure(status: int, code: AudioErrorCode | Literal["model_loading"]) -> JSONResponse:
    return JSONResponse(status_code=status, content=ErrorResponse(code=code).model_dump())


async def read_audio(request: Request) -> bytes:
    declared_length = request.headers.get("content-length")
    if declared_length is not None:
        try:
            validate_audio_size(int(declared_length))
        except ValueError:
            pass
    body = bytearray()
    async for chunk in request.stream():
        validate_audio_size(len(body) + len(chunk))
        body.extend(chunk)
    return bytes(body)


def build_router(
    current_transcription: Callable[[], Transcribe | None], model: str, head: str
) -> APIRouter:
    router = APIRouter(prefix="/v1")

    @router.get("/health")
    async def health() -> HealthResponse:
        status: Literal["loading", "ready"] = (
            "ready" if current_transcription() is not None else "loading"
        )
        return HealthResponse(status=status, model=model, head=head)

    @router.post(
        "/transcriptions",
        response_model=TranscriptionResponse,
        responses={status: {"model": ErrorResponse} for status in (413, 415, 422, 503)},
        openapi_extra={
            "requestBody": {
                "required": True,
                "content": {
                    media_type.value: {"schema": {"type": "string", "format": "binary"}}
                    for media_type in AudioType
                },
            }
        },
    )
    async def transcribe(request: Request) -> JSONResponse | TranscriptionResponse:
        case = current_transcription()
        if case is None:
            return failure(503, "model_loading")
        try:
            media_type = parse_content_type(request.headers.get("content-type", ""))
            audio = await read_audio(request)
            result = await run_in_threadpool(case.execute, media_type, audio)
        except AudioError as error:
            return failure(ERROR_STATUS[error.code], error.code)
        return TranscriptionResponse(
            text=result.text,
            duration_ms=result.duration_ms,
            decode_ms=result.decode_ms,
            model=model,
            head=head,
        )

    return router
