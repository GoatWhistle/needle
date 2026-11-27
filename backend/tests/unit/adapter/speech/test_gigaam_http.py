import asyncio

import httpx
import pytest

from app.adapter.speech.gigaam_http import GigaAMHttpRecognizer
from app.usecase.interface.speech import (
    AudioTooLarge,
    AudioTooLong,
    AudioUnsupported,
    SpeechStatus,
    SpeechTimeout,
    SpeechUnavailable,
    Transcript,
)


def test_sends_raw_audio_and_preserves_content_type_parameters() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert request.url.path == "/v1/transcriptions"
        assert request.headers["Content-Type"] == "audio/webm;codecs=opus"
        assert request.content == b"voice"
        return httpx.Response(
            200,
            json={
                "text": "Касперский.",
                "duration_ms": 4800,
                "decode_ms": 600,
                "model": "v4_ctc",
                "head": "e2e",
            },
        )

    async def transcribe() -> Transcript:
        recognizer = GigaAMHttpRecognizer(transport=httpx.MockTransport(respond))
        try:
            return await recognizer.transcribe(b"voice", "audio/webm;codecs=opus")
        finally:
            await recognizer.aclose()

    assert asyncio.run(transcribe()) == Transcript("Касперский.", 4800, "v4_ctc")


@pytest.mark.parametrize(
    ("status", "code", "failure"),
    [
        (415, "unsupported_audio", AudioUnsupported),
        (413, "audio_too_large", AudioTooLarge),
        (422, "audio_too_long", AudioTooLong),
        (422, "audio_unreadable", AudioUnsupported),
        (503, "model_loading", SpeechUnavailable),
        (500, "surprise", SpeechUnavailable),
    ],
)
def test_maps_speech_errors(status: int, code: str, failure: type[Exception]) -> None:
    async def transcribe() -> None:
        transport = httpx.MockTransport(lambda _: httpx.Response(status, json={"code": code}))
        recognizer = GigaAMHttpRecognizer(transport=transport)
        try:
            await recognizer.transcribe(b"audio", "audio/wav")
        finally:
            await recognizer.aclose()

    with pytest.raises(failure):
        asyncio.run(transcribe())


@pytest.mark.parametrize(
    ("error", "failure"),
    [(httpx.ReadTimeout, SpeechTimeout), (httpx.ConnectError, SpeechUnavailable)],
)
def test_translates_transport_failures(
    error: type[httpx.RequestError], failure: type[Exception]
) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        raise error("network failure", request=request)

    async def transcribe() -> None:
        recognizer = GigaAMHttpRecognizer(transport=httpx.MockTransport(respond))
        try:
            await recognizer.transcribe(b"audio", "audio/wav")
        finally:
            await recognizer.aclose()

    with pytest.raises(failure):
        asyncio.run(transcribe())


def test_timeout_covers_the_entire_transcription() -> None:
    async def respond(_: httpx.Request) -> httpx.Response:
        await asyncio.Future()
        raise AssertionError("A request awaiting a response should time out")

    async def transcribe() -> None:
        recognizer = GigaAMHttpRecognizer(timeout_s=0.01, transport=httpx.MockTransport(respond))
        try:
            await recognizer.transcribe(b"audio", "audio/wav")
        finally:
            await recognizer.aclose()

    with pytest.raises(SpeechTimeout):
        asyncio.run(asyncio.wait_for(transcribe(), timeout=1))


def test_status_shares_and_refreshes_the_health_result_after_ten_seconds() -> None:
    now_s = 8.0
    current_status = "loading"

    async def respond(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/v1/health"
        status = current_status
        await asyncio.sleep(0)
        return httpx.Response(200, json={"status": status, "model": "v4_ctc", "head": "e2e"})

    async def check() -> None:
        nonlocal now_s, current_status
        recognizer = GigaAMHttpRecognizer(
            transport=httpx.MockTransport(respond), clock=lambda: now_s
        )
        try:
            available = await asyncio.gather(recognizer.status(), recognizer.status())
            assert tuple(available) == (SpeechStatus(False, None), SpeechStatus(False, None))

            current_status = "ready"
            now_s = 17.99
            assert await recognizer.status() == SpeechStatus(False, None)

            now_s = 18.0
            assert await recognizer.status() == SpeechStatus(True, "v4_ctc")
        finally:
            await recognizer.aclose()

    asyncio.run(check())


def test_status_is_unavailable_when_the_service_cannot_be_reached() -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    async def check() -> SpeechStatus:
        recognizer = GigaAMHttpRecognizer(transport=httpx.MockTransport(respond))
        try:
            return await recognizer.status()
        finally:
            await recognizer.aclose()

    assert asyncio.run(check()) == SpeechStatus(False, None)
