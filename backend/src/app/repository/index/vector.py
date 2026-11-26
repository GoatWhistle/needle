from collections.abc import Iterable, Sequence

import numpy as np
from faiss import IndexFlatIP

from app.domain.search import Hit
from app.usecase.dto import VectorRecord


class FaissIndex:
    def __init__(self, rows: Iterable[VectorRecord]) -> None:
        documents: list[tuple[Hit, VectorRecord]] = []
        for row in rows:
            if row.family_id is not None and row.category_id is None:
                documents.append((Hit(kind="family", id=row.family_id, score=0), row))
            elif row.category_id is not None and row.family_id is None:
                documents.append((Hit(kind="category", id=row.category_id, score=0), row))
            else:
                raise ValueError("Each vector must identify one family or category")

        documents.sort(key=lambda document: (document[0].kind, document[0].id))
        self._hits = [hit for hit, _ in documents]
        self._index: IndexFlatIP | None = None
        if not documents:
            return

        vectors = np.asarray([row.vector for _, row in documents], dtype=np.float32)
        if (
            not vectors.shape[1]
            or not np.isfinite(vectors).all()
            or not np.any(vectors, axis=1).all()
        ):
            raise ValueError("Indexed vectors must be finite, nonempty and nonzero")
        vectors /= np.sqrt(np.einsum("ij,ij->i", vectors, vectors))[:, None]
        self._index = IndexFlatIP(vectors.shape[1])
        self._index.add(vectors)

    def search(self, vector: Sequence[float], limit: int) -> list[Hit]:
        if self._index is None or limit <= 0:
            return []
        query = np.asarray([vector], dtype=np.float32)
        if query.shape != (1, self._index.d):
            raise ValueError("Query vector dimension does not match the index")
        if not np.isfinite(query).all() or not np.any(query):
            return []
        query /= np.linalg.norm(query)
        size = len(self._hits)
        count = min(limit + 1, size)
        scores, labels = self._index.search(query, count)
        while count < size and scores[0, limit - 1] == scores[0, count - 1]:
            count = min(count * 2, size)
            scores, labels = self._index.search(query, count)
        hits = sorted(zip(scores[0], labels[0], strict=True), key=lambda hit: (-hit[0], hit[1]))
        return [
            Hit(kind=self._hits[row].kind, id=self._hits[row].id, score=float(score))
            for score, row in hits[:limit]
        ]
