from pathlib import Path

import pytest

from speech.adapter.ffmpeg_decoder import FFmpegDecoder
from speech.adapter.gigaam_model import GigaAMRecognizer
from speech.adapter.gigaam_weights import require_weights
from speech.domain.audio_limits import AudioType
from speech.settings import model_directory
from speech.usecase.transcribe import Transcribe

FIXTURE = Path(__file__).parents[2] / "fixtures" / "kaspersky-milena.wav"


@pytest.mark.model
def test_prepared_gigaam_transcribes_the_milena_fixture() -> None:
    recognizer = GigaAMRecognizer.from_checkpoint(require_weights(model_directory()), 2)
    transcribe = Transcribe(FFmpegDecoder(), recognizer)

    result = transcribe.execute(AudioType.WAV, FIXTURE.read_bytes())

    assert result.text == "касперский для бизнеса"
    assert result.duration_ms > 0
