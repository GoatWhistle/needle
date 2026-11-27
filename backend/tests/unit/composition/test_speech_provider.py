import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings, load_settings

STATUS = "/api/v1/speech/status"
TRANSCRIPTIONS = "/api/v1/speech/transcriptions"


def test_default_status_and_transcription_are_unavailable() -> None:
    with TestClient(create_app(Settings())) as client:
        status = client.get(STATUS)
        failed = client.post(TRANSCRIPTIONS, files={"audio": ("clip.wav", b"x", "audio/wav")})

    assert status.json() == {"available": False, "model": None, "max_seconds": 15}
    assert failed.status_code == 503
    assert failed.json()["code"] == "speech_unavailable"


def test_status_is_unavailable_when_configured_recognizer_cannot_connect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail(client: httpx.AsyncClient, request: httpx.Request) -> httpx.Response:
        assert request.url == "http://speech:8000/v1/health"
        raise httpx.ConnectError("connection refused", request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", fail)
    with TestClient(create_app(load_settings({"SPEECH_RECOGNIZER": "gigaam"}))) as client:
        status = client.get(STATUS)

    assert status.status_code == 200
    assert status.json() == {"available": False, "model": None, "max_seconds": 15}
