from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from app.domain.catalog_identity import catalog_key


@dataclass(frozen=True, slots=True)
class SearchObservation:
    id: UUID
    session: UUID
    query: str
    created_at: datetime
    failed: bool
    clicked_priced: int | None
    priced: frozenset[int]


@dataclass(slots=True)
class QueryCluster:
    queries: dict[str, int] = field(default_factory=dict)
    followups: list[tuple[UUID, UUID, int]] = field(default_factory=list)

    @property
    def target(self) -> int | None:
        targets = {fid for _, _, fid in self.followups}
        return next(iter(targets)) if len(targets) == 1 else None


def cluster_queries(observations: Sequence[SearchObservation]) -> dict[str, QueryCluster]:
    clusters: dict[str, QueryCluster] = defaultdict(QueryCluster)
    last: dict[UUID, SearchObservation] = {}
    for row in sorted(observations, key=lambda r: (r.created_at, r.id)):
        key = catalog_key(row.query)
        if row.failed and key:
            counts = clusters[key].queries
            counts[row.query] = counts.get(row.query, 0) + 1
        previous = last.get(row.session)
        if previous and previous.failed and row.clicked_priced is not None:
            previous_key = catalog_key(previous.query)
            if (
                previous_key
                and previous_key != key
                and row.clicked_priced not in previous.priced
                and 0 < (row.created_at - previous.created_at).total_seconds() <= 60
            ):
                clusters[previous_key].followups.append((previous.id, row.id, row.clicked_priced))
        last[row.session] = row
    return dict(clusters)
