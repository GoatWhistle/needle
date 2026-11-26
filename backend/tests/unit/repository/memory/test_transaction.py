import asyncio

from tests.test_storage_contract import check_revision_contract

from app.repository.memory.uow import MemoryStore


def test_uncommitted_seed_can_retry() -> None:
    asyncio.run(check_revision_contract(MemoryStore().transaction))
