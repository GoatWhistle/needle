import asyncio

from tests.test_storage_contract import check_activity_contract, check_revision_contract

from app.repository.memory.uow import MemoryStore


def test_uncommitted_seed_can_retry() -> None:
    asyncio.run(check_revision_contract(MemoryStore().transaction))


def test_activity_uses_the_same_transaction_boundary() -> None:
    asyncio.run(check_activity_contract(MemoryStore().transaction, 121231))
