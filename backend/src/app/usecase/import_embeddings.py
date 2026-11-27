from collections.abc import Callable, Iterable, Iterator
from math import isfinite

from app.usecase.dto import VectorRecord
from app.usecase.interface.storage import UnitOfWorkFactory


class ImportEmbeddings:
    def __init__(self, uow: UnitOfWorkFactory) -> None:
        self.uow = uow

    async def execute(
        self,
        *,
        digest: str,
        model: str,
        dimensions: int,
        read: Callable[[], Iterable[tuple[str, int, list[float]]]],
    ) -> bool:
        async with self.uow() as tx:
            if not await tx.catalog.reserve("embeddings", digest):
                return False
            ids = {
                "family": await tx.catalog.family_ids(),
                "category": await tx.catalog.category_ids(),
            }
            if not all(ids.values()):
                raise ValueError("Import the catalog before installing embeddings")
            await tx.catalog.add_vectors(self._select(read(), ids, model, dimensions))
            await tx.commit()
        return True

    @staticmethod
    def _select(
        rows: Iterable[tuple[str, int, list[float]]],
        ids: dict[str, set[int]],
        model: str,
        dimensions: int,
    ) -> Iterator[VectorRecord]:
        remaining = {kind: targets.copy() for kind, targets in ids.items()}
        for kind, id_, vector in rows:
            if id_ not in ids[kind]:
                continue
            if id_ not in remaining[kind]:
                raise ValueError(f"Duplicate {kind} embedding for {id_}")
            if len(vector) != dimensions or not all(map(isfinite, vector)):
                raise ValueError(f"Invalid {kind} embedding for {id_}")
            remaining[kind].remove(id_)
            yield VectorRecord(
                family_id=id_ if kind == "family" else None,
                category_id=id_ if kind == "category" else None,
                model=model,
                vector=vector,
            )
        for kind, missing in remaining.items():
            if missing:
                raise ValueError(f"Snapshot lacks {len(missing)} {kind} embeddings")
