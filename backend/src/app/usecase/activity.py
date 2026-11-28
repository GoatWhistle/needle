from collections import Counter
from datetime import datetime
from uuid import UUID

from app.domain.errors import DomainError
from app.domain.journal import Outcome, failure, reformulation_pairs, shortfall
from app.usecase.activity_measurements import measurements
from app.usecase.dto import SearchRecord
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.search_results import FailedSearch, QueryCount, SearchMetrics


class SearchNotFound(DomainError):
    code = "search_not_found"
    message = "Search or shown result not found"


def search_outcome(record: SearchRecord) -> Outcome:
    groups = record.trace.get("top_four")
    shown = (
        any(group["products"] for group in groups)
        if groups is not None
        else bool(record.shown_family_ids)
    )
    return Outcome(
        record.session_id,
        record.query,
        record.normalized,
        record.available_count,
        record.clicked_family_id is not None,
        record.ordered,
        record.created_at,
        shown,
        record.trace.get("priced_matches"),
        record.trace.get("has_priced_match"),
    )


class SearchActivity:
    def __init__(self, uow: UnitOfWorkFactory, absent_cases: dict[str, str] | None = None) -> None:
        self.uow = uow
        self.absent_cases = absent_cases or {}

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

    async def metrics(self, start: datetime, synthetic: bool, engine: str) -> SearchMetrics:
        async with self.uow() as tx:
            records = [
                r
                for r in await tx.journal.since(start)
                if r.synthetic == synthetic and r.engine == engine
            ]
        outcomes = [search_outcome(record) for record in records]
        failed = [(r, o) for r, o in zip(records, outcomes, strict=True) if failure(o)]
        shortages = [shortfall(outcome) for outcome in outcomes]
        top = Counter(o.query for o in outcomes)
        pairs = reformulation_pairs(outcomes)
        return SearchMetrics(
            measurements=measurements(records, [row for row, _ in failed], self.absent_cases),
            searches=len(records),
            empty=sum(not o.shown for o in outcomes),
            shortfalls=shortages.count(True),
            shortfalls_measured=len(shortages) - shortages.count(None),
            failures_measured=sum(failure(o) is not None for o in outcomes),
            failed=len(failed),
            reformulations=len(pairs),
            reformulation_examples=list(dict.fromkeys(pairs))[:10],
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
