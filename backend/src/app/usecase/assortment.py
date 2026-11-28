from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol
from uuid import UUID

from app.domain.catalog_identity import catalog_key
from app.domain.errors import DomainError
from app.domain.query_clusters import QueryCluster, cluster_queries
from app.usecase.assortment_catalog import CatalogSuggestion, FamilyChoice
from app.usecase.assortment_record import GapDecision, GapOutcome
from app.usecase.dto import Recommendation, SearchRecord
from app.usecase.failure_observations import observation
from app.usecase.interface.storage import UnitOfWork, UnitOfWorkFactory


class GroupNotFound(DomainError):
    code = "failure_group_not_found"
    message = "Failure group not found in the selected period"


class InvalidGapDecision(DomainError):
    code = "invalid_gap_decision"
    message = "Provide a basis and select a catalog family only for a present product"


class CatalogCheck(Protocol):
    async def check(self, query: str) -> CatalogSuggestion: ...
    def family(self, family_id: int) -> FamilyChoice | None: ...
    def families(self, query: str) -> list[FamilyChoice]: ...


@dataclass(frozen=True, slots=True)
class FollowUp:
    from_query: str
    query: str
    clicked_family_id: int | None
    clicked_family_name: str | None
    created_at: datetime


@dataclass(frozen=True, slots=True)
class FailureGroup:
    group_key: str
    queries: dict[str, int]
    first_search_at: datetime
    last_search_at: datetime
    sessions: int
    searches: int
    followups: list[FollowUp]
    suggestion: CatalogSuggestion
    decision: GapDecision | None


def utc_now() -> datetime:
    return datetime.now(UTC)


def distinct_sessions(cluster: QueryCluster) -> int:
    return len({row.session for row in cluster.failures})


def ordered_queries(cluster: QueryCluster) -> list[str]:
    return sorted(cluster.queries, key=lambda query: (-cluster.queries[query], query))


class ReviewAssortment:
    def __init__(
        self, uow: UnitOfWorkFactory, catalog: CatalogCheck, now: Callable[[], datetime] = utc_now
    ) -> None:
        self.uow = uow
        self.catalog = catalog
        self.now = now

    async def _group(
        self, tx: UnitOfWork, key: str, synthetic: bool, days: int
    ) -> tuple[QueryCluster, dict[UUID, SearchRecord]]:
        if not 1 <= days <= 365:
            raise ValueError("Expected a lookback of 1 to 365 days")
        rows: dict[UUID, SearchRecord] = {
            row.id: row
            for row in await tx.journal.since(self.now() - timedelta(days=days))
            if row.engine == "smart" and row.synthetic == synthetic
        }
        group = cluster_queries([observation(row) for row in rows.values()]).get(key)
        if group is None:
            raise GroupNotFound()
        return group, rows

    async def detail(self, key: str, *, synthetic: bool, days: int) -> FailureGroup:
        key = catalog_key(key)
        async with self.uow() as tx:
            group, rows = await self._group(tx, key, synthetic, days)
            current = (await tx.assortment.latest(synthetic, key)).get(key)
        queries = ordered_queries(group)
        followups = []
        for before, after in group.reformulations:
            clicked = rows[after.id].clicked_family_id
            family = self.catalog.family(clicked) if clicked is not None else None
            followups.append(
                FollowUp(
                    before.query,
                    after.query,
                    clicked,
                    family.name if family else None,
                    after.created_at,
                )
            )
        return FailureGroup(
            key,
            {q: group.queries[q] for q in queries},
            group.failures[0].created_at,
            group.failures[-1].created_at,
            distinct_sessions(group),
            len(group.failures),
            followups,
            await self.catalog.check(queries[0]),
            current,
        )

    async def record(
        self,
        key: str,
        *,
        synthetic: bool,
        days: int,
        outcome: GapOutcome,
        basis: str,
        family_id: int | None,
    ) -> GapDecision:
        basis = basis.strip()
        family = self.catalog.family(family_id) if family_id is not None else None
        if (
            outcome not in ("present", "absent_in_feed", "insufficient_data")
            or not 1 <= len(basis) <= 500
            or (outcome == "present" and family is None)
            or (outcome != "present" and family_id is not None)
        ):
            raise InvalidGapDecision()
        key = catalog_key(key)
        async with self.uow() as tx:
            await tx.assortment.lock(synthetic, key)
            group, _ = await self._group(tx, key, synthetic, days)
            decision = GapDecision(
                group_key=key,
                synthetic=synthetic,
                outcome=outcome,
                basis=basis,
                family_id=family_id,
                decided_at=self.now(),
                queries=ordered_queries(group),
                first_search_at=group.failures[0].created_at,
                last_search_at=group.failures[-1].created_at,
                sessions=distinct_sessions(group),
                searches=len(group.failures),
            )
            if family and outcome == "present":
                await self._propose(tx, decision, family)
            await tx.assortment.append(decision)
            await tx.commit()
        return decision

    async def _propose(self, tx: UnitOfWork, decision: GapDecision, family: FamilyChoice) -> None:
        pending = await tx.proposals.pending(decision.synthetic)
        if any(
            p.kind == "synonym"
            and p.family_id == family.id
            and catalog_key(p.synonym_text or "") == decision.group_key
            for p in pending
        ):
            return
        await tx.proposals.create(
            Recommendation(
                kind="synonym",
                cause="not_found",
                queries=decision.queries,
                search_count=decision.searches,
                synonym_text=decision.queries[0],
                family_id=family.id,
                synthetic=decision.synthetic,
                evidence={"target_name": family.name, "staff_basis": decision.basis},
            )
        )

    async def confirmed(self, synthetic: bool) -> list[GapDecision]:
        async with self.uow() as tx:
            decisions = await tx.assortment.latest(synthetic)
        return sorted(
            (d for d in decisions.values() if d.outcome == "absent_in_feed"),
            key=lambda d: (d.decided_at, d.group_key),
            reverse=True,
        )
