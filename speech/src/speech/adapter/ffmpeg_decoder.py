from pathlib import Path
from subprocess import CalledProcessError, TimeoutExpired, run
from tempfile import NamedTemporaryFile

from speech.domain.audio_limits import (
    MAX_AUDIO_SAMPLES,
    SAMPLE_RATE,
    AudioError,
    AudioErrorCode,
    AudioType,
)

PIPE_DEMUXERS = {
    AudioType.WEBM: "matroska",
    AudioType.OGG: "ogg",
    AudioType.WAV: "wav",
    AudioType.MPEG: "mp3",
}


class FFmpegDecoder:
    def __init__(self, temporary_directory: Path | None = None) -> None:
        self._temporary_directory = temporary_directory

    def decode(self, audio_type: AudioType, audio: bytes) -> bytes:
        if audio_type is AudioType.MP4:
            with NamedTemporaryFile(suffix=".mp4", dir=self._temporary_directory) as source:
                source.write(audio)
                source.flush()
                return self._decode(
                    (
                        "-protocol_whitelist",
                        "file,pipe",
                        "-f",
                        "mov",
                        "-enable_drefs",
                        "0",
                        "-use_absolute_path",
                        "0",
                        "-i",
                        source.name,
                    ),
                    None,
                )
        demuxer = PIPE_DEMUXERS[audio_type]
        return self._decode(("-protocol_whitelist", "pipe", "-f", demuxer, "-i", "pipe:0"), audio)

    def _decode(self, input_arguments: tuple[str, ...], audio: bytes | None) -> bytes:
        try:
            output = run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-xerror",
                    "-threads",
                    "1",
                    "-filter_threads",
                    "1",
                    *input_arguments,
                    "-map",
                    "0:a:0",
                    "-af",
                    f"aresample={SAMPLE_RATE},atrim=end_sample={MAX_AUDIO_SAMPLES + 1}",
                    "-ac",
                    "1",
                    "-ar",
                    str(SAMPLE_RATE),
                    "-f",
                    "s16le",
                    "pipe:1",
                ],
                input=audio,
                capture_output=True,
                check=True,
                timeout=8,
            )
        except (CalledProcessError, TimeoutExpired):
            raise AudioError(AudioErrorCode.UNREADABLE) from None
        if not output.stdout:
            raise AudioError(AudioErrorCode.UNREADABLE)
        return output.stdout
