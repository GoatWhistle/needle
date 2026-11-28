from collections.abc import Callable
from dataclasses import dataclass
from threading import BoundedSemaphore
from time import perf_counter
from typing import Protocol

from speech.domain.audio_limits import AudioType, decoded_duration_ms, validate_audio_size


class AudioDecoder(Protocol):
    def decode(self, audio_type: AudioType, audio: bytes) -> bytes: ...


class Recognizer(Protocol):
    def recognize(self, pcm: bytes) -> str: ...


@dataclass(frozen=True, slots=True)
class Transcription:
    text: str
    duration_ms: int
    decode_ms: int


class Transcribe:
    def __init__(
        self,
        decoder: AudioDecoder,
        recognizer: Recognizer,
        clock: Callable[[], float] = perf_counter,
    ) -> None:
        self._decoder = decoder
        self._recognizer = recognizer
        self._clock = clock
        self._inference_slot = BoundedSemaphore(1)

    def execute(self, audio_type: AudioType, audio: bytes) -> Transcription:
        validate_audio_size(len(audio))
        with self._inference_slot:
            pcm = self._decoder.decode(audio_type, audio)
            duration_ms = decoded_duration_ms(pcm)
            if pcm.count(b"\0") == len(pcm):
                return Transcription("", duration_ms, 0)
            started = self._clock()
            prediction = self._recognizer.recognize(pcm)
            decode_ms = round((self._clock() - started) * 1000)
        text = prediction if any(char.isalnum() for char in prediction) else ""
        return Transcription(text, duration_ms, decode_ms)
