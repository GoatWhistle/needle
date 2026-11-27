from datetime import UTC, datetime
from uuid import uuid4

from app.usecase.dto import ModelAnswer, Recommendation, SearchRecord
from app.usecase.interface.storage import UnitOfWorkFactory


async def check_revision_contract(uow: UnitOfWorkFactory) -> None:
    async with uow() as tx:
        assert await tx.catalog.reserve("contract", "one")
    async with uow() as tx:
        assert await tx.catalog.reserve("contract", "two")
        await tx.commit()
    async with uow() as tx:
        assert not await tx.catalog.reserve("contract", "two")


async def check_activity_contract(uow: UnitOfWorkFactory, family_id: int) -> None:
    now = datetime.now(UTC)
    record = SearchRecord(
        id=uuid4(),
        session_id=uuid4(),
        customer_id=None,
        engine="smart",
        query="sample",
        normalized="sample",
        intent={},
        shown_family_ids=[family_id],
        available_count=1,
        trace={"steps": []},
        synthetic=True,
        created_at=now,
    )
    answer = ModelAnswer(
        task="intent",
        input_key="sample",
        model="test",
        output={"ok": True},
        input_tokens=1,
        output_tokens=2,
    )
    async with uow() as tx:
        await tx.journal.append(record)
        await tx.cache.save(answer)
        proposal_id = await tx.proposals.create(
            Recommendation(
                kind="catalog_gap",
                cause="not_in_catalog",
                queries=["sample"],
                search_count=1,
                evidence={"queries": ["sample"]},
                gap_description="sample product",
            )
        )
        await tx.commit()
    async with uow() as tx:
        assert await tx.journal.get(record.id) == record
        assert record in await tx.journal.since(now)
        assert not await tx.journal.interact(record.id, 0, True)
        assert await tx.journal.interact(record.id, family_id, True)
        assert await tx.cache.get("intent", "sample", "test") == answer
        assert proposal_id in [p.id for p in await tx.proposals.pending()]
        assert await tx.proposals.decide(proposal_id, accept=False)
        assert not await tx.proposals.decide(proposal_id, accept=True)
        await tx.commit()
    async with uow() as tx:
        clicked = await tx.journal.get(record.id)
        assert clicked is not None and clicked.ordered and clicked.clicked_family_id == family_id
        assert not await tx.proposals.pending()
