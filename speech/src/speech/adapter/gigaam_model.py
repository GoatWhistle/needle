from pathlib import Path
from typing import Protocol, cast

import gigaam
import torch
from torch import Tensor
from torch.nn.functional import pad

from speech.adapter.gigaam_weights import MODEL_HEAD

MIN_FEATURE_SAMPLES = 400


class DualHeadModel(Protocol):
    def forward(self, features: Tensor, feature_lengths: Tensor) -> tuple[Tensor, Tensor]: ...

    def decode(self, encoded: Tensor, lengths: Tensor) -> dict[str, list[str]]: ...


class GigaAMRecognizer:
    def __init__(self, model: DualHeadModel) -> None:
        self._model = model

    @classmethod
    def from_checkpoint(cls, path: Path, threads: int) -> "GigaAMRecognizer":
        torch.set_num_threads(threads)
        if torch.get_num_interop_threads() != 1:
            torch.set_num_interop_threads(1)
        model = gigaam.load_model(str(path), device="cpu")
        if not isinstance(model, gigaam.GigaAMDualASR):
            raise TypeError("The GigaAM checkpoint does not contain the configured speech model")
        return cls(cast(DualHeadModel, model))

    def recognize(self, pcm: bytes) -> str:
        with torch.inference_mode():
            waveform = torch.frombuffer(bytearray(pcm), dtype=torch.int16).float() / 32_768
            if waveform.numel() < MIN_FEATURE_SAMPLES:
                waveform = pad(waveform, (0, MIN_FEATURE_SAMPLES - waveform.numel()))
            lengths = torch.tensor([waveform.numel()])
            encoded, encoded_lengths = self._model.forward(waveform.unsqueeze(0), lengths)
            return self._model.decode(encoded, encoded_lengths)[MODEL_HEAD][0]
