from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from app.domain.journal import failure, reformulations
from app.usecase.dto import SearchRecord
from app.usecase.failure_observations import search_outcome
from app.usecase.interface.storage import JournalRepository, UnitOfWorkFactory
from app.usecase.search import Search
from app.usecase.search_results import SearchResult

type Engine = Literal["baseline", "smart"]
ENGINES: tuple[Engine, ...] = ("baseline", "smart")


@dataclass(frozen=True, slots=True)
class Formulation:
    key: str
    query: str
    acceptable: frozenset[int]


@dataclass(frozen=True, slots=True)
class Visit:
    key: str
    steps: tuple[Formulation, ...]


@dataclass(frozen=True, slots=True)
class Event:
    session: UUID
    id: UUID
    engine: Engine
    step: Formulation
    offset: int


def events(cohort: str, visits: Sequence[Visit]) -> list[Event]:
    if not visits or len({visit.key for visit in visits}) != len(visits):
        raise ValueError("Traffic requires nonempty visits with unique identifiers")
    scope = uuid5(NAMESPACE_URL, "needle/synthetic/traffic/v1/" + cohort)
    result = []
    offset = 0
    for visit in visits:
        if not visit.steps:
            raise ValueError("Traffic visit has no queries")
        for engine in ENGINES:
            session = uuid5(scope, engine + "/" + visit.key)
            for index, step in enumerate(visit.steps):
                result.append(
                    Event(session, uuid5(session, str(index)), engine, step, offset + index * 15)
                )
        offset += len(visit.steps) * 15
    return result


def click(result: SearchResult, acceptable: frozenset[int]) -> int | None:
    for group in result.groups:
        for p in group.products:
            eligible = p.role in {"exact", "replacement"} or (
                result.engine == "baseline" and p.role is None and p.verdict == "exact"
            )
            if eligible and p.available and p.price_kopecks > 0 and p.family_id in acceptable:
                return p.family_id
    return None


@dataclass(frozen=True, slots=True)
class Counts:
    sessions: int
    searches: int
    clicks: int
    failures: int
    reformulations: int
    failed_then_clicked: int


def counts(records: list[SearchRecord]) -> dict[str, Counts]:
    result: dict[str, Counts] = {}
    for engine in ENGINES:
        subset = [r for r in records if r.engine == engine]
        outcomes = [search_outcome(r) for r in subset]
        last: dict[UUID, SearchRecord] = {}
        recovered = 0
        for r in sorted(subset, key=lambda row: row.created_at):
            prev = last.get(r.session_id)
            if prev and prev.normalized != r.normalized and r.clicked_family_id is not None:
                recovered += bool(failure(search_outcome(prev))) and (
                    r.created_at - prev.created_at <= timedelta(seconds=60)
                )
            last[r.session_id] = r
        result[engine] = Counts(
            len(last),
            len(subset),
            sum(o.clicked for o in outcomes),
            sum(bool(failure(o)) for o in outcomes),
            reformulations(outcomes),
            recovered,
        )
    return result


class SimulateTraffic:
    def __init__(self, search: Search, uow: UnitOfWorkFactory) -> None:
        self.search = search
        self.uow = uow

    async def _existing(self, journal: JournalRepository, plan: list[Event]) -> list[SearchRecord]:
        found = []
        for event in plan:
            row = await journal.get(event.id)
            if (
                not row
                or not row.synthetic
                or (row.session_id, row.engine, row.query)
                != (event.session, event.engine, event.step.query)
            ):
                raise ValueError(
                    "Stored synthetic cohort is incomplete or mismatches its definition"
                )
            found.append(row)
        return found

    async def execute(self, cohort: str, visits: Sequence[Visit]) -> tuple[bool, dict[str, Counts]]:
        if self.search.tasks is not None:
            raise ValueError("Traffic simulation requires keyless search")
        plan = events(cohort, visits)
        component = "synthetic-traffic/v1/" + cohort
        definition = [
            (str(e.id), e.step.key, e.step.query, sorted(e.step.acceptable), e.offset) for e in plan
        ]
        digest = sha256(repr(definition).encode()).hexdigest()
        async with self.uow() as tx:
            if not await tx.catalog.reserve(component, digest):
                return False, counts(await self._existing(tx.journal, plan))
        start = datetime.now(UTC) - timedelta(seconds=max(e.offset for e in plan))
        records = []
        for e in plan:
            result = await self.search.execute(
                e.step.query,
                e.session,
                engine=e.engine,
                synthetic=True,
                log=False,
            )
            result = replace(
                result,
                search_id=e.id,
                trace={**result.trace, "synthetic_cohort": cohort, "traffic_case": e.step.key},
            )
            record = result.record(start + timedelta(seconds=e.offset), synthetic=True)
            records.append(replace(record, clicked_family_id=click(result, e.step.acceptable)))
        async with self.uow() as tx:
            if not await tx.catalog.reserve(component, digest):
                return False, counts(await self._existing(tx.journal, plan))
            for record in records:
                await tx.journal.append(replace(record, clicked_family_id=None))
                if record.clicked_family_id is not None and not await tx.journal.interact(
                    record.id, record.clicked_family_id, ordered=False
                ):
                    raise ValueError("Synthetic click did not match a displayed family")
            await tx.commit()
        return True, counts(records)
