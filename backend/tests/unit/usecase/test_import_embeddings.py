import asyncio

import pytest

from app.repository.memory.uow import MemoryStore
from app.usecase.dto import Catalog, Category, Family
from app.usecase.import_embeddings import ImportEmbeddings


def test_incomplete_snapshot_rolls_back_and_can_be_retried() -> None:
    asyncio.run(verify_retry())


async def verify_retry() -> None:
    store = MemoryStore()
    family = Family(id=1, name="Example", vendor="vendor", category_id=2, product_type="software")
    category = Category(id=2, name="Category", parent_id=None)
    async with store.transaction() as tx:
        await tx.catalog.save_catalog(
            Catalog(
                vendors=(),
                categories=(category,),
                families=(family,),
                hardware_families={},
            )
        )
        await tx.commit()
    installer = ImportEmbeddings(store.transaction)
    rows = [("family", 1, [1.0])]
    with pytest.raises(ValueError, match="lacks 1 category"):
        await installer.execute(digest="sample", model="test", dimensions=1, read=lambda: rows)
    assert store.state.catalog.vectors == []
    rows.append(("category", 2, [0.5]))
    assert await installer.execute(digest="sample", model="test", dimensions=1, read=lambda: rows)
    assert not await installer.execute(
        digest="sample", model="test", dimensions=1, read=lambda: rows
    )
    assert len(store.state.catalog.vectors) == 2
