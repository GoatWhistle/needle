import io
import subprocess
import wave
from pathlib import Path

import pytest

from speech.adapter.ffmpeg_decoder import FFmpegDecoder
from speech.domain.audio_limits import AudioError, AudioErrorCode, AudioType


def wave_bytes(samples: int, rate: int = 16_000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(b"\1\0" * samples)
    return buffer.getvalue()


@pytest.mark.parametrize("samples", [240_000, 240_001, 360_000])
def test_decoder_preserves_exact_duration_boundary(samples: int) -> None:
    decoded = FFmpegDecoder().decode(AudioType.WAV, wave_bytes(samples))

    assert len(decoded) == min(samples, 240_001) * 2


@pytest.mark.parametrize(
    ("format_name", "codec", "media_type"),
    [
        ("webm", "libopus", AudioType.WEBM),
        ("ogg", "libopus", AudioType.OGG),
        ("mp3", "libmp3lame", AudioType.MPEG),
    ],
)
def test_compressed_pipe_formats_decode_to_mono_16khz(
    format_name: str, codec: str, media_type: AudioType
) -> None:
    encoded = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=600:duration=2:sample_rate=48000",
            "-ac",
            "2",
            "-c:a",
            codec,
            "-f",
            format_name,
            "pipe:1",
        ],
        capture_output=True,
        check=True,
        timeout=10,
    )
    decoded = FFmpegDecoder().decode(media_type, encoded.stdout)

    assert 63_000 < len(decoded) < 68_000
    assert any(decoded)


def test_decodes_mp4_with_index_after_audio_and_removes_temporary_input(tmp_path: Path) -> None:
    encoded = tmp_path / "input.m4a"
    spool = tmp_path / "spool"
    spool.mkdir()
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=600:duration=12",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            encoded,
        ],
        check=True,
        timeout=10,
    )
    audio = encoded.read_bytes()
    assert 0 < audio.index(b"mdat") < audio.index(b"moov")
    assert len(audio) > 128_000

    decoded = FFmpegDecoder(temporary_directory=spool).decode(AudioType.MP4, audio)

    assert 380_000 < len(decoded) < 390_000
    assert any(decoded)
    assert list(spool.iterdir()) == []


def test_invalid_mp4_removes_temporary_input(tmp_path: Path) -> None:
    with pytest.raises(AudioError) as caught:
        FFmpegDecoder(temporary_directory=tmp_path).decode(AudioType.MP4, b"invalid")

    assert caught.value.code is AudioErrorCode.UNREADABLE
    assert list(tmp_path.iterdir()) == []


def test_invalid_pipe_audio_is_reported_as_unreadable() -> None:
    with pytest.raises(AudioError) as caught:
        FFmpegDecoder().decode(AudioType.WEBM, b"invalid")

    assert caught.value.code is AudioErrorCode.UNREADABLE
