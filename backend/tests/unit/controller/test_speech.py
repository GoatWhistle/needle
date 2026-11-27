import asyncio
from collections.abc import AsyncIterator, Iterator
from tempfile import SpooledTemporaryFile

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette import formparsers

from app.adapter.log.stdlib import StdlibLogger
from app.controller.errors import ErrorHandlers
from app.controller.router import api_router_v1
from app.usecase.interface.speech import (
    AudioTooLarge,
    AudioTooLong,
    AudioUnsupported,
    NoSpeech,
    SpeechTimeout,
    SpeechUnavailable,
)
from app.usecase.transcribe_query import TranscribedQuery

TRANSCRIPTIONS = "/api/v1/speech/transcriptions"


class FakeTranscribe:
    failure: Exception | None = None

    async def execute(self, audio: bytes, content_type: str) -> TranscribedQuery:
        assert audio
        assert content_type == "audio/wav"
        if self.failure is not None:
            raise self.failure
        return TranscribedQuery("касперский", "Касперский.", 1234, 35, "v4_ctc")


@pytest.fixture
def speech_client() -> Iterator[tuple[TestClient, FakeTranscribe]]:
    app = FastAPI()
    app.include_router(api_router_v1)
    ErrorHandlers(StdlibLogger("test-speech")).register(app)
    usecase = FakeTranscribe()
    app.state.transcribe_query = usecase
    with TestClient(app) as client:
        yield client, usecase


def test_multipart_upload_returns_query(speech_client: tuple[TestClient, FakeTranscribe]) -> None:
    client, _ = speech_client
    response = client.post(TRANSCRIPTIONS, files={"audio": ("clip.wav", b"x", "audio/wav")})

    assert response.status_code == 200
    assert response.json() == {
        "text": "касперский",
        "raw_text": "Касперский.",
        "duration_ms": 1234,
        "latency_ms": 35,
        "model": "v4_ctc",
    }


@pytest.mark.parametrize(("size", "status"), [(1_048_576, 200), (1_048_577, 413), (2_097_152, 413)])
def test_audio_body_boundaries(
    speech_client: tuple[TestClient, FakeTranscribe], size: int, status: int
) -> None:
    client, _ = speech_client
    response = client.post(TRANSCRIPTIONS, files={"audio": ("clip.wav", b"x" * size, "audio/wav")})

    assert response.status_code == status
    if status == 413:
        assert response.json()["code"] == "audio_too_large"


@pytest.mark.parametrize("size", [42, 1_048_576, 1_048_577, 2_097_152])
def test_audio_uploads_are_closed_without_using_disk(
    speech_client: tuple[TestClient, FakeTranscribe], monkeypatch: pytest.MonkeyPatch, size: int
) -> None:
    spooled_files: list[SpooledTemporaryFile[bytes]] = []

    class InMemoryOnlyUpload(SpooledTemporaryFile[bytes]):
        def rollover(self) -> None:
            raise AssertionError("Audio must stay in memory")

    def track_upload(max_size: int) -> SpooledTemporaryFile[bytes]:
        file = InMemoryOnlyUpload(max_size=max_size)
        spooled_files.append(file)
        return file

    monkeypatch.setattr(formparsers, "SpooledTemporaryFile", track_upload)
    client, _ = speech_client
    response = client.post(TRANSCRIPTIONS, files={"audio": ("clip.wav", b"x" * size, "audio/wav")})

    assert response.status_code == (200 if size <= 1_048_576 else 413)
    if size <= 1_048_576:
        assert spooled_files
    assert all(file.closed for file in spooled_files)


def test_missing_audio_returns_validation_envelope(
    speech_client: tuple[TestClient, FakeTranscribe],
) -> None:
    client, _ = speech_client
    response = client.post(TRANSCRIPTIONS)

    assert response.status_code == 422
    assert response.json() == {"code": "validation_error", "message": "Invalid request: body.audio"}


@pytest.mark.parametrize(
    ("failure", "status", "code"),
    [
        (SpeechUnavailable(), 503, "speech_unavailable"),
        (AudioTooLarge(), 413, "audio_too_large"),
        (AudioTooLong(), 422, "audio_too_long"),
        (AudioUnsupported(), 415, "audio_unsupported"),
        (NoSpeech(), 422, "no_speech"),
        (SpeechTimeout(), 504, "speech_timeout"),
    ],
)
def test_errors_use_the_public_envelope(
    speech_client: tuple[TestClient, FakeTranscribe],
    failure: Exception,
    status: int,
    code: str,
) -> None:
    client, usecase = speech_client
    usecase.failure = failure
    response = client.post(TRANSCRIPTIONS, files={"audio": ("clip.wav", b"x", "audio/wav")})

    assert response.status_code == status
    assert response.json() == {
        "code": code,
        "message": str(failure),
    }


def test_chunked_audio_is_closed_when_the_total_multipart_limit_is_exceeded(
    speech_client: tuple[TestClient, FakeTranscribe], monkeypatch: pytest.MonkeyPatch
) -> None:
    created: list[SpooledTemporaryFile[bytes]] = []

    def track_upload(max_size: int) -> SpooledTemporaryFile[bytes]:
        file = SpooledTemporaryFile[bytes](max_size=max_size)
        created.append(file)
        return file

    async def chunks() -> AsyncIterator[bytes]:
        yield (
            b'--clip\r\nContent-Disposition: form-data; name="audio"; filename="a.wav"\r\n'
            b"Content-Type: audio/wav\r\n\r\nx"
        )
        yield b"x" * 2_097_152

    async def submit() -> httpx.Response:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=speech_client[0].app), base_url="http://test"
        ) as client:
            return await client.post(
                TRANSCRIPTIONS,
                content=chunks(),
                headers={"Content-Type": "multipart/form-data; boundary=clip"},
            )

    monkeypatch.setattr(formparsers, "SpooledTemporaryFile", track_upload)
    response = asyncio.run(submit())

    assert response.status_code == 413
    assert response.json()["code"] == "audio_too_large"
    assert created and all(file.closed for file in created)


def test_openapi_documents_the_multipart_field_and_error_schema(
    speech_client: tuple[TestClient, FakeTranscribe],
) -> None:
    client, _ = speech_client
    operation = client.get("/openapi.json").json()["paths"][TRANSCRIPTIONS]["post"]

    request = operation["requestBody"]["content"]["multipart/form-data"]["schema"]
    assert request["properties"]["audio"] == {"type": "string", "format": "binary"}
    assert request["required"] == ["audio"]

    for status in ("413", "415", "422", "503", "504"):
        error = operation["responses"][status]["content"]["application/json"]["schema"]
        assert error == {"$ref": "#/components/schemas/ErrorResponse"}
