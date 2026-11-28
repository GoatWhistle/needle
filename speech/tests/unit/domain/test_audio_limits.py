import pytest

from speech.domain.audio_limits import (
    AudioError,
    AudioErrorCode,
    AudioType,
    decoded_duration_ms,
    parse_content_type,
    validate_audio_size,
)


@pytest.mark.parametrize(
    ("media_type", "expected"),
    [
        ("audio/webm;codecs=opus", AudioType.WEBM),
        (" AUDIO/OGG ; codecs=opus ", AudioType.OGG),
        ("audio/mp4", AudioType.MP4),
        ("audio/wav", AudioType.WAV),
        ("audio/mpeg", AudioType.MPEG),
    ],
)
def test_supported_content_types(media_type: str, expected: AudioType) -> None:
    assert parse_content_type(media_type) is expected


@pytest.mark.parametrize("media_type", ["", "application/octet-stream", "video/webm"])
def test_unsupported_content_type(media_type: str) -> None:
    with pytest.raises(AudioError) as caught:
        parse_content_type(media_type)
    assert caught.value.code is AudioErrorCode.UNSUPPORTED


def test_size_accepts_one_mib() -> None:
    validate_audio_size(1_048_576)


def test_size_rejects_one_byte_over_one_mib() -> None:
    with pytest.raises(AudioError) as caught:
        validate_audio_size(1_048_577)
    assert caught.value.code is AudioErrorCode.TOO_LARGE


def test_duration_accepts_exactly_fifteen_seconds() -> None:
    assert decoded_duration_ms(bytes(480_000)) == 15_000


def test_duration_rejects_one_sample_over_fifteen_seconds() -> None:
    with pytest.raises(AudioError) as caught:
        decoded_duration_ms(bytes(480_002))
    assert caught.value.code is AudioErrorCode.TOO_LONG


@pytest.mark.parametrize("pcm", [b"", b"\0"])
def test_duration_requires_nonempty_complete_samples(pcm: bytes) -> None:
    with pytest.raises(AudioError) as caught:
        decoded_duration_ms(pcm)
    assert caught.value.code is AudioErrorCode.UNREADABLE
