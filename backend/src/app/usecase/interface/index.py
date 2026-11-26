from collections.abc import Sequence
from typing import Protocol

from app.domain.search import Hit


class TextIndex(Protocol):
    def search(self, query: str, limit: int) -> list[Hit]: ...


class VectorIndex(Protocol):
    def search(self, vector: Sequence[float], limit: int) -> list[Hit]: ...


class SuggestionIndex(Protocol):
    def families(self, prefix: str, limit: int) -> list[int]: ...
