import asyncio
from collections.abc import Callable

import pytest

from app.usecase.interface.speech import (
    AudioTooLarge,
    AudioTooLong,
    AudioUnsupported,
    NoSpeech,
    SpeechStatus,
    SpeechTimeout,
    SpeechUnavailable,
    Transcript,
)
from app.usecase.transcribe_query import TranscribedQuery, TranscribeQuery


class FakeRecognizer:
    def __init__(self, transcript: Transcript, failure: Exception | None = None) -> None:
        self.transcript = transcript
        self.failure = failure

    async def status(self) -> SpeechStatus:
        return SpeechStatus(available=True, model="v4_ctc")

    async def transcribe(self, audio: bytes, content_type: str) -> Transcript:
        if self.failure is not None:
            raise self.failure
        return self.transcript

    async def aclose(self) -> None:
        pass


def transcriber(raw_text: str = "Касперский.", duration_ms: int = 3600) -> FakeRecognizer:
    return FakeRecognizer(Transcript(text=raw_text, duration_ms=duration_ms, model="v4_ctc"))


def clock() -> Callable[[], float]:
    return iter((6.0, 6.125)).__next__


def test_returns_cleaned_and_raw_text_with_elapsed_time() -> None:
    usecase = TranscribeQuery(transcriber(), clock=clock())

    assert asyncio.run(usecase.execute(b"x" * 1_048_576, "audio/webm;codecs=opus")) == (
        TranscribedQuery(
            text="касперский",
            raw_text="Касперский.",
            duration_ms=3600,
            latency_ms=125,
            model="v4_ctc",
        )
    )


@pytest.mark.parametrize(
    ("audio", "content_type", "error"),
    [
        (b"x" * (1_048_576 + 1), "audio/webm", AudioTooLarge),
        (b"audio", "application/octet-stream", AudioUnsupported),
        (b"", "audio/wav", AudioUnsupported),
    ],
)
def test_rejects_invalid_input_before_recognition(
    audio: bytes, content_type: str, error: type[Exception]
) -> None:
    recognizer = FakeRecognizer(Transcript("", 0, "v4_ctc"), AssertionError())
    with pytest.raises(error):
        asyncio.run(TranscribeQuery(recognizer).execute(audio, content_type))


def test_rejects_decoded_audio_longer_than_fifteen_seconds() -> None:
    with pytest.raises(AudioTooLong):
        asyncio.run(TranscribeQuery(transcriber(duration_ms=15_001)).execute(b"audio", "audio/wav"))


def test_accepts_exactly_fifteen_decoded_seconds() -> None:
    result = asyncio.run(
        TranscribeQuery(transcriber(duration_ms=15_000)).execute(b"audio", "audio/wav")
    )
    assert result.duration_ms == 15_000


def test_rejects_a_transcript_without_query_text() -> None:
    with pytest.raises(NoSpeech):
        asyncio.run(TranscribeQuery(transcriber(" ... ")).execute(b"audio", "audio/wav"))


@pytest.mark.parametrize("failure", [SpeechTimeout(), SpeechUnavailable()])
def test_preserves_provider_failure_for_the_caller(failure: Exception) -> None:
    recognizer = FakeRecognizer(Transcript("", 0, "v4_ctc"), failure)
    with pytest.raises(type(failure)):
        asyncio.run(TranscribeQuery(recognizer).execute(b"audio", "audio/wav"))
