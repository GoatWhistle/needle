from asyncio import Lock, timeout
from collections.abc import Callable
from time import monotonic

import httpx

from app.domain.errors import DomainError
from app.usecase.interface.speech import (
    AudioTooLarge,
    AudioTooLong,
    AudioUnsupported,
    SpeechStatus,
    SpeechTimeout,
    SpeechUnavailable,
    Transcript,
)

STATUS_CACHE_SECONDS = 10
UNAVAILABLE = SpeechStatus(available=False, model=None)
ERRORS: dict[tuple[int, str], type[DomainError]] = {
    (415, "unsupported_audio"): AudioUnsupported,
    (413, "audio_too_large"): AudioTooLarge,
    (422, "audio_too_long"): AudioTooLong,
    (422, "audio_unreadable"): AudioUnsupported,
    (503, "model_loading"): SpeechUnavailable,
}


class GigaAMHttpRecognizer:
    def __init__(
        self,
        base_url: str = "http://speech:8000",
        timeout_s: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
        *,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._client = httpx.AsyncClient(base_url=base_url, timeout=timeout_s, transport=transport)
        self._timeout_s = timeout_s
        self._clock = clock
        self._cached_status: tuple[float, SpeechStatus] | None = None
        self._status_lock = Lock()

    async def status(self) -> SpeechStatus:
        async with self._status_lock:
            cached = self._cached_status
            if cached is not None and self._clock() < cached[0]:
                return cached[1]
            status = await self._check_health()
            self._cached_status = (self._clock() + STATUS_CACHE_SECONDS, status)
            return status

    async def _check_health(self) -> SpeechStatus:
        try:
            response = await self._send(self._client.build_request("GET", "/v1/health"))
        except (SpeechUnavailable, SpeechTimeout):
            return UNAVAILABLE
        if response.status_code != 200:
            return UNAVAILABLE
        match _payload(response):
            case {"status": "ready", "model": str(model), "head": str()} if model:
                return SpeechStatus(available=True, model=model)
            case _:
                return UNAVAILABLE

    async def transcribe(self, audio: bytes, content_type: str) -> Transcript:
        request = self._client.build_request(
            "POST", "/v1/transcriptions", content=audio, headers={"Content-Type": content_type}
        )
        response = await self._send(request)
        payload = _payload(response)
        if response.status_code != 200:
            match payload:
                case {"code": str(code)}:
                    raise ERRORS.get((response.status_code, code), SpeechUnavailable)()
                case _:
                    raise SpeechUnavailable()
        match payload:
            case {"text": str(text), "duration_ms": int(duration_ms), "model": str(model)} if (
                type(duration_ms) is int and duration_ms >= 0 and model
            ):
                return Transcript(text=text, duration_ms=duration_ms, model=model)
            case _:
                raise SpeechUnavailable()

    async def _send(self, request: httpx.Request) -> httpx.Response:
        try:
            async with timeout(self._timeout_s):
                return await self._client.send(request)
        except (httpx.TimeoutException, TimeoutError) as exc:
            raise SpeechTimeout() from exc
        except httpx.HTTPError as exc:
            raise SpeechUnavailable() from exc

    async def aclose(self) -> None:
        await self._client.aclose()


def _payload(response: httpx.Response) -> object:
    try:
        return response.json()
    except ValueError:
        return None
