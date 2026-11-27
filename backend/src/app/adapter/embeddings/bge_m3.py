import asyncio
from collections.abc import Sequence
from pathlib import Path
from threading import Lock

from huggingface_hub.constants import HF_HUB_CACHE
from sentence_transformers import SentenceTransformer

from app.adapter.embeddings.snapshot import model_directory
from app.domain.inference import Vector

MAX_TOKENS = 128


class BgeM3:
    def __init__(self, device: str = "cpu") -> None:
        self._lock = Lock()
        location = model_directory(Path(HF_HUB_CACHE))
        if not (location / "pytorch_model.bin").is_file():
            raise FileNotFoundError(
                f"Missing local BGE-M3 weights at {location}. Run app.prepare_encoder."
            )
        self._model: SentenceTransformer | None = SentenceTransformer(
            str(location),
            device=device,
            local_files_only=True,
        )
        self._model.max_seq_length = MAX_TOKENS
        if device == "mps":
            self._model.half()

    def _encode(self, texts: Sequence[str]) -> list[Vector]:
        with self._lock:
            if self._model is None:
                raise RuntimeError("Embedding encoder is closed")
            if not texts:
                return []
            vectors = self._model.encode(
                list(texts),
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
                batch_size=32,
            )
            return [vector.astype("float32").tolist() for vector in vectors]

    async def embed_queries(self, texts: Sequence[str]) -> list[Vector]:
        return await asyncio.to_thread(self._encode, texts)

    async def embed_documents(self, texts: Sequence[str]) -> list[Vector]:
        return await asyncio.to_thread(self._encode, texts)

    def _close(self) -> None:
        with self._lock:
            self._model = None

    async def aclose(self) -> None:
        await asyncio.to_thread(self._close)
