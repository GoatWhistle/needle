from dataclasses import dataclass

import pytest

from speech.domain.audio_limits import AudioError, AudioErrorCode, AudioType
from speech.usecase.transcribe import Transcribe, Transcription


@dataclass
class Decoder:
    pcm: bytes

    def decode(self, audio_type: AudioType, audio: bytes) -> bytes:
        assert audio_type is AudioType.WEBM
        assert audio == b"audio"
        return self.pcm


@dataclass
class Recognizer:
    text: str

    def recognize(self, pcm: bytes) -> str:
        assert pcm == b"\1\0" * 16_000
        return self.text


class UnexpectedRecognizer:
    def recognize(self, pcm: bytes) -> str:
        pytest.fail("silence or overlong audio reached the model")


def test_transcription_keeps_model_text_and_reports_audio_and_decode_duration() -> None:
    times = iter([0.0, 0.125])
    case = Transcribe(Decoder(b"\1\0" * 16_000), Recognizer("Касперский."), times.__next__)

    assert case.execute(AudioType.WEBM, b"audio") == Transcription("Касперский.", 1_000, 125)


@pytest.mark.parametrize("prediction", ["", " … ", "!?."])
def test_transcription_returns_empty_text_for_a_nonverbal_prediction(prediction: str) -> None:
    case = Transcribe(Decoder(b"\1\0" * 16_000), Recognizer(prediction))

    assert case.execute(AudioType.WEBM, b"audio").text == ""


def test_silence_never_reaches_the_model() -> None:
    case = Transcribe(Decoder(bytes(32_000)), UnexpectedRecognizer())

    assert case.execute(AudioType.WEBM, b"audio") == Transcription("", 1_000, 0)


def test_duration_is_checked_before_model_inference() -> None:
    case = Transcribe(Decoder(bytes(480_002)), UnexpectedRecognizer())

    with pytest.raises(AudioError) as caught:
        case.execute(AudioType.WEBM, b"audio")
    assert caught.value.code is AudioErrorCode.TOO_LONG
