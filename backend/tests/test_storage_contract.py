from app.usecase.interface.storage import UnitOfWorkFactory


async def check_revision_contract(uow: UnitOfWorkFactory) -> None:
    async with uow() as tx:
        assert await tx.catalog.reserve("contract", "one")
    async with uow() as tx:
        assert await tx.catalog.reserve("contract", "two")
        await tx.commit()
    async with uow() as tx:
        assert not await tx.catalog.reserve("contract", "two")
