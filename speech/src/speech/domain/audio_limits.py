from enum import StrEnum

MAX_AUDIO_BYTES = 1024 * 1024
SAMPLE_RATE = 16_000
SAMPLE_BYTES = 2
MAX_AUDIO_SAMPLES = 15 * SAMPLE_RATE


class AudioType(StrEnum):
    WEBM = "audio/webm"
    OGG = "audio/ogg"
    MP4 = "audio/mp4"
    WAV = "audio/wav"
    MPEG = "audio/mpeg"


class AudioErrorCode(StrEnum):
    UNSUPPORTED = "unsupported_audio"
    TOO_LARGE = "audio_too_large"
    TOO_LONG = "audio_too_long"
    UNREADABLE = "audio_unreadable"


class AudioError(Exception):
    def __init__(self, code: AudioErrorCode) -> None:
        super().__init__(code)
        self.code = code


def parse_content_type(content_type: str) -> AudioType:
    media_type = content_type.split(";", 1)[0].strip().lower()
    try:
        return AudioType(media_type)
    except ValueError:
        raise AudioError(AudioErrorCode.UNSUPPORTED) from None


def validate_audio_size(size: int) -> None:
    if size > MAX_AUDIO_BYTES:
        raise AudioError(AudioErrorCode.TOO_LARGE)


def decoded_duration_ms(pcm: bytes) -> int:
    samples, extra_bytes = divmod(len(pcm), SAMPLE_BYTES)
    if not samples or extra_bytes:
        raise AudioError(AudioErrorCode.UNREADABLE)
    if samples > MAX_AUDIO_SAMPLES:
        raise AudioError(AudioErrorCode.TOO_LONG)
    return samples * 1000 // SAMPLE_RATE
