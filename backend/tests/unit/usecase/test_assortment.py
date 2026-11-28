import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.repository.memory.uow import MemoryStore
from app.usecase.activity import SearchActivity
from app.usecase.assortment import ReviewAssortment
from app.usecase.assortment_catalog import CatalogSuggestion, FamilyChoice
from app.usecase.dto import SearchRecord


class Catalog:
    async def check(self, query: str) -> CatalogSuggestion:
        return CatalogSuggestion("insufficient_data", "no_evidence")

    def family(self, family_id: int) -> FamilyChoice | None:
        return FamilyChoice(3, "Product", "Vendor") if family_id == 3 else None

    def families(self, query: str) -> list[FamilyChoice]:
        return []


def test_latest_decision_controls_gap_and_present_queues_synonym() -> None:
    async def scenario() -> None:
        store = MemoryStore()
        now = datetime.now(UTC)
        service = ReviewAssortment(store.transaction, Catalog(), lambda: now)
        async with store.transaction() as tx:
            await tx.journal.append(
                SearchRecord(
                    id=uuid4(),
                    session_id=uuid4(),
                    customer_id=None,
                    engine="smart",
                    query="Unknown Alias",
                    normalized="unknown alias",
                    intent={},
                    shown_family_ids=[],
                    available_count=0,
                    trace={},
                    synthetic=False,
                    created_at=now,
                )
            )
            await tx.commit()
        absent = await service.record(
            "unknown alias",
            synthetic=False,
            days=7,
            outcome="absent_in_feed",
            basis="Feed checked",
            family_id=None,
        )
        assert await service.confirmed(False) == [absent]
        assert not await service.confirmed(True)
        activity = SearchActivity(store.transaction)
        since = now - timedelta(days=1)
        assert (await activity.metrics(since, False, "smart")).measurements.absent_searches == 1
        reopened = await service.record(
            "unknown alias",
            synthetic=False,
            days=7,
            outcome="insufficient_data",
            basis="Review later",
            family_id=None,
        )
        assert not await service.confirmed(False)
        assert (await service.detail("unknown alias", synthetic=False, days=7)).decision == reopened
        for _ in range(2):
            present = await service.record(
                "unknown alias",
                synthetic=False,
                days=7,
                outcome="present",
                basis="Found a family",
                family_id=3,
            )
        assert (await service.detail("unknown alias", synthetic=False, days=7)).decision == present
        assert not await service.confirmed(False)
        assert (await activity.metrics(since, False, "smart")).measurements.absent_searches == 0
        async with store.transaction() as tx:
            proposals = await tx.proposals.pending(False)
        assert [(p.synonym_text, p.family_id) for p in proposals] == [("Unknown Alias", 3)]

    asyncio.run(scenario())
