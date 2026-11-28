from dataclasses import dataclass
from typing import Protocol

from app.domain.errors import DomainError


@dataclass(frozen=True, slots=True)
class SpeechStatus:
    available: bool
    model: str | None


@dataclass(frozen=True, slots=True)
class Transcript:
    text: str
    duration_ms: int
    model: str


class SpeechRecognizer(Protocol):
    async def status(self) -> SpeechStatus: ...

    async def transcribe(self, audio: bytes, content_type: str) -> Transcript: ...

    async def aclose(self) -> None: ...


class SpeechUnavailable(DomainError):
    code = "speech_unavailable"
    message = "Speech recognition is unavailable"


class SpeechTimeout(DomainError):
    code = "speech_timeout"
    message = "Speech recognition timed out"


class AudioTooLarge(DomainError):
    code = "audio_too_large"
    message = "The audio exceeds the size limit"


class AudioTooLong(DomainError):
    code = "audio_too_long"
    message = "The audio exceeds the duration limit"


class AudioUnsupported(DomainError):
    code = "audio_unsupported"
    message = "The audio format is unsupported or unreadable"


class NoSpeech(DomainError):
    code = "no_speech"
    message = "No speech was recognized"
