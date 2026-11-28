import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass
from threading import Event

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from speech.controller.http import build_router
from speech.domain.audio_limits import AudioError, AudioErrorCode, AudioType
from speech.usecase.transcribe import Recognizer, Transcribe

WAV = {"Content-Type": "audio/wav"}


@dataclass
class Decoder:
    pcm: bytes = b"\1\0" * 16_000

    def decode(self, audio_type: AudioType, audio: bytes) -> bytes:
        if not audio:
            raise AudioError(AudioErrorCode.UNREADABLE)
        return self.pcm


class Words:
    def recognize(self, pcm: bytes) -> str:
        return "Касперский для бизнеса"


def make_app(case: Transcribe | None) -> FastAPI:
    app = FastAPI()
    app.include_router(build_router(lambda: case, "v4_ctc", "raw"))
    return app


@pytest.mark.parametrize("ready", [False, True])
def test_health_returns_model_and_current_readiness(ready: bool) -> None:
    case = Transcribe(Decoder(), Words()) if ready else None
    response = TestClient(make_app(case)).get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready" if ready else "loading",
        "model": "v4_ctc",
        "head": "raw",
    }


def test_transcription_accepts_raw_audio_and_returns_contract_fields() -> None:
    clock = iter([0.0, 0.125])
    case = Transcribe(Decoder(), Words(), clock.__next__)
    response = TestClient(make_app(case)).post(
        "/v1/transcriptions", headers={"Content-Type": "audio/webm;codecs=opus"}, content=b"clip"
    )

    assert response.status_code == 200
    assert response.json() == {
        "text": "Касперский для бизнеса",
        "duration_ms": 1_000,
        "decode_ms": 125,
        "model": "v4_ctc",
        "head": "raw",
    }


def test_silence_is_a_success_with_an_empty_transcript() -> None:
    case = Transcribe(Decoder(bytes(32_000)), Words())
    response = TestClient(make_app(case)).post("/v1/transcriptions", headers=WAV, content=b"clip")

    assert response.status_code == 200
    assert response.json()["text"] == ""


@pytest.mark.parametrize(
    ("media_type", "body", "pcm", "ready", "status", "code"),
    [
        ("text/plain", b"clip", bytes(32_000), True, 415, "unsupported_audio"),
        ("audio/wav", b"x" * 1_048_577, bytes(32_000), True, 413, "audio_too_large"),
        ("audio/wav", b"clip", bytes(480_002), True, 422, "audio_too_long"),
        ("audio/wav", b"", bytes(32_000), True, 422, "audio_unreadable"),
        ("audio/wav", b"clip", bytes(32_000), False, 503, "model_loading"),
    ],
)
def test_transcription_errors_have_the_contract_code(
    media_type: str, body: bytes, pcm: bytes, ready: bool, status: int, code: str
) -> None:
    case = Transcribe(Decoder(pcm), Words()) if ready else None
    response = TestClient(make_app(case)).post(
        "/v1/transcriptions", headers={"Content-Type": media_type}, content=body
    )

    assert (response.status_code, response.json()) == (status, {"code": code})


def test_stream_stops_being_read_on_the_first_oversized_chunk() -> None:
    async def body() -> AsyncIterator[bytes]:
        yield b"x" * 1_048_576
        yield b"x"
        pytest.fail("The stream was read beyond the configured limit")

    async def run() -> httpx.Response:
        app = make_app(Transcribe(Decoder(), Words()))
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://tests"
        ) as client:
            return await client.post("/v1/transcriptions", headers=WAV, content=body())

    response = asyncio.run(run())
    assert (response.status_code, response.json()) == (413, {"code": "audio_too_large"})


def test_inference_does_not_overlap_when_the_first_request_is_cancelled() -> None:
    first_entered, first_released, second_decoding = Event(), Event(), Event()

    class BlockingRecognizer:
        def recognize(self, pcm: bytes) -> str:
            if pcm == b"\1\0":
                first_entered.set()
                assert first_released.wait(3)
            return "Готово"

    class RequestedDecoder:
        def decode(self, audio_type: AudioType, audio: bytes) -> bytes:
            if audio == b"first":
                return b"\1\0"
            second_decoding.set()
            return b"\2\0"

    async def run(recognizer: Recognizer) -> None:
        app = make_app(Transcribe(RequestedDecoder(), recognizer))
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://tests"
        ) as client:
            first = asyncio.create_task(
                client.post("/v1/transcriptions", headers=WAV, content=b"first")
            )
            try:
                assert await asyncio.to_thread(first_entered.wait, 2)
                first.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await first
                second = asyncio.create_task(
                    client.post("/v1/transcriptions", headers=WAV, content=b"second")
                )
                assert not await asyncio.to_thread(second_decoding.wait, 0.1)
            finally:
                first_released.set()
            assert (await second).json()["text"] == "Готово"

    asyncio.run(run(BlockingRecognizer()))
