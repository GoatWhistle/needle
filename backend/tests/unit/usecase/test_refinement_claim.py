import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.repository.memory.activity import MemoryJournal


def test_only_one_claim_can_run_and_expired_work_is_not_reclaimed() -> None:
    async def scenario() -> None:
        journal = MemoryJournal()
        search_id, session = uuid4(), uuid4()
        now = datetime.now(UTC)
        await journal.start_refinement(
            search_id, session, {"revision": 1}, [42], "eligible", now + timedelta(seconds=8)
        )
        assert await journal.claim_refinement(search_id, uuid4(), now) is None
        claim = await journal.claim_refinement(search_id, session, now)
        assert claim and claim.status == "claimed"
        repeat = await journal.claim_refinement(search_id, session, now)
        assert repeat and repeat.status == "pending"
        expired = await journal.claim_refinement(search_id, session, now + timedelta(seconds=9))
        assert expired and expired.status == "expired"

    asyncio.run(scenario())
