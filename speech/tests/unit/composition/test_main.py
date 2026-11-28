from pathlib import Path
from threading import Event
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient

from speech.domain.audio_limits import AudioType
from speech.main import build_app, create_app
from speech.usecase.transcribe import Recognizer


class Decoder:
    def decode(self, audio_type: AudioType, audio: bytes) -> bytes:
        return b"\1\0"


class LoadedRecognizer:
    def recognize(self, pcm: bytes) -> str:
        return "Готово"


def test_lifespan_exposes_loading_then_ready_and_releases_the_recognizer() -> None:
    entered, release = Event(), Event()

    def load(checkpoint: Path) -> Recognizer:
        entered.set()
        assert release.wait(5)
        return LoadedRecognizer()

    app = build_app(Decoder(), lambda: Path("/prepared"), load)
    with TestClient(app) as client:
        try:
            assert entered.wait(2)
            assert client.get("/v1/health").json()["status"] == "loading"
            response = client.post(
                "/v1/transcriptions", content=b"clip", headers={"Content-Type": "audio/wav"}
            )
            assert response.status_code == 503
        finally:
            release.set()
        deadline = monotonic() + 2
        while monotonic() < deadline:
            if client.get("/v1/health").json()["status"] == "ready":
                break
            sleep(0.01)
        assert client.get("/v1/health").json()["status"] == "ready"

    assert TestClient(app).get("/v1/health").json()["status"] == "loading"


def test_missing_weights_fail_at_startup_before_listening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SPEECH_MODEL_DIR", str(tmp_path))
    with pytest.raises(RuntimeError, match="Run speech-prepare"), TestClient(create_app()):
        pytest.fail("The process started without a prepared checkpoint")
