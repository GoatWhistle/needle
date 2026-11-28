from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter

from app.domain.spoken_query import (
    AUDIO_TYPES,
    MAX_AUDIO_BYTES,
    MAX_AUDIO_SECONDS,
    clean_transcript,
)
from app.usecase.interface.speech import (
    AudioTooLarge,
    AudioTooLong,
    AudioUnsupported,
    NoSpeech,
    SpeechRecognizer,
    SpeechStatus,
)


@dataclass(frozen=True, slots=True)
class TranscribedQuery:
    text: str
    raw_text: str
    duration_ms: int
    latency_ms: int
    model: str


class TranscribeQuery:
    def __init__(self, recognizer: SpeechRecognizer, *, clock: Callable[[], float] = perf_counter):
        self._recognizer = recognizer
        self._clock = clock

    async def status(self) -> SpeechStatus:
        return await self._recognizer.status()

    async def execute(self, audio: bytes, content_type: str) -> TranscribedQuery:
        if len(audio) > MAX_AUDIO_BYTES:
            raise AudioTooLarge()
        media_type = content_type.split(";", 1)[0].strip().lower()
        if not audio or media_type not in AUDIO_TYPES:
            raise AudioUnsupported()
        started = self._clock()
        transcript = await self._recognizer.transcribe(audio, content_type)
        if transcript.duration_ms > MAX_AUDIO_SECONDS * 1000:
            raise AudioTooLong()
        text = clean_transcript(transcript.text)
        if not text:
            raise NoSpeech()
        return TranscribedQuery(
            text=text,
            raw_text=transcript.text,
            duration_ms=transcript.duration_ms,
            latency_ms=round((self._clock() - started) * 1000),
            model=transcript.model,
        )
