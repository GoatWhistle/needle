from collections import Counter
from datetime import datetime
from uuid import UUID

from app.domain.errors import DomainError
from app.domain.journal import failure, reformulations, shortfall
from app.usecase.activity_groups import daily_searches, groups
from app.usecase.activity_measurements import measurements
from app.usecase.dto import SearchRecord
from app.usecase.failure_observations import search_outcome
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.search_results import FailedSearch, QueryCount, SearchMetrics


class SearchNotFound(DomainError):
    code = "search_not_found"
    message = "Search or shown result not found"


class SearchActivity:
    def __init__(self, uow: UnitOfWorkFactory) -> None:
        self.uow = uow

    async def record(self, id_: UUID, family_id: int, ordered: bool) -> None:
        async with self.uow() as tx:
            if not await tx.journal.interact(id_, family_id, ordered):
                raise SearchNotFound()
            await tx.commit()

    async def get(self, id_: UUID) -> SearchRecord:
        async with self.uow() as tx:
            record = await tx.journal.get(id_)
            if record is None:
                raise SearchNotFound()
            return record

    async def metrics(
        self, start: datetime, synthetic: bool, engine: str, *, end: datetime | None = None
    ) -> SearchMetrics:
        async with self.uow() as tx:
            records = [
                r
                for r in await tx.journal.since(start)
                if r.synthetic == synthetic
                and r.engine == engine
                and (end is None or r.created_at <= end)
            ]
            decisions = await tx.assortment.latest(synthetic) if engine == "smart" else {}
        outcomes = [search_outcome(record) for record in records]
        failed = [(r, o) for r, o in zip(records, outcomes, strict=True) if failure(o)]
        failed_rows = [row for row, _ in failed]
        end = end or max((row.created_at for row in records), default=start)
        shortages = [shortfall(outcome) for outcome in outcomes]
        top = Counter(o.query for o in outcomes)
        return SearchMetrics(
            measurements=measurements(records, failed_rows, decisions),
            searches=len(records),
            sessions=len({row.session_id for row in records}),
            daily=daily_searches(records, failed_rows, start, end),
            popular_intents=groups(records)[:20],
            failed_intents=groups(failed_rows),
            empty=sum(not o.shown for o in outcomes),
            shortfalls=shortages.count(True),
            shortfalls_measured=len(shortages) - shortages.count(None),
            failures_measured=sum(failure(o) is not None for o in outcomes),
            failed=len(failed),
            reformulations=reformulations(outcomes),
            orders=sum(o.ordered for o in outcomes),
            abandoned_failures=sum(not o.clicked for _, o in failed),
            top_queries=[QueryCount(query, n) for query, n in top.most_common(20)],
            failures=[
                FailedSearch(
                    search_id=r.id,
                    query=o.query,
                    available_count=o.available_count,
                    clicked=o.clicked,
                    created_at=o.created_at,
                )
                for r, o in reversed(failed[-50:])
            ],
        )
