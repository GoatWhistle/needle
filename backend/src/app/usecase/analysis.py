from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from time import perf_counter
from typing import Protocol

from app.domain.catalog_identity import catalog_key
from app.domain.inference import JsonSchema
from app.domain.journal import failure
from app.domain.model_cost import model_cost_rub
from app.domain.query_clusters import QueryCluster, SearchObservation, cluster_queries
from app.domain.search import SearchCatalog, SearchFamily
from app.domain.search_alias import SearchAlias
from app.usecase.activity import search_outcome
from app.usecase.dto import Recommendation, SearchRecord
from app.usecase.interface.proposal_check import CandidateProbe, ProposalCheck
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import Diagnosis, FailureAnalyst
from app.usecase.online_search import decide


class CatalogSource(Protocol):
    @property
    def catalog(self) -> SearchCatalog: ...


@dataclass(frozen=True, slots=True)
class AnalysisSummary:
    clusters: int
    checked: int
    created: int
    steps: tuple[JsonSchema, ...] = ()


def observation(row: SearchRecord) -> SearchObservation:
    priced = frozenset(
        p["family_id"]
        for group in row.trace.get("top_four") or []
        for p in group["products"]
        if p.get("role") in ("exact", "replacement")
    )
    clicked = row.clicked_family_id
    return SearchObservation(
        row.id,
        row.session_id,
        row.query,
        row.created_at,
        failure(search_outcome(row)) is True,
        clicked if clicked in priced and row.available_count > 0 else None,
        priced,
    )


class RunAnalysis:
    def __init__(
        self,
        uow: UnitOfWorkFactory,
        search: CatalogSource,
        gate: ProposalCheck,
        analyst: FailureAnalyst | None = None,
        probe: Callable[[], CandidateProbe] | None = None,
        absent_cases: dict[str, str] | None = None,
    ) -> None:
        self.uow = uow
        self.search = search
        self.gate = gate
        self.analyst = analyst
        self.probe = probe
        self.absent_cases = absent_cases or {}

    async def execute(
        self,
        synthetic: bool,
        days: int,
        use_model: bool = True,
        *,
        recheck_pending: bool = False,
        cluster_key: str | None = None,
    ) -> AnalysisSummary:
        if not 1 <= days <= 365:
            raise ValueError("Expected a lookback of 1 to 365 days")
        async with self.uow() as tx:
            pending = await tx.proposals.pending(synthetic) if recheck_pending else []
            rows = await tx.journal.since(datetime.now(UTC) - timedelta(days=days))
        clusters = cluster_queries(
            [observation(r) for r in rows if r.engine == "smart" and r.synthetic == synthetic]
        )
        if cluster_key is not None:
            clusters = {k: v for k, v in clusters.items() if k == catalog_key(cluster_key)}
        existing = {catalog_key(p.synonym_text): p.family_id for p in pending if p.synonym_text}
        absent = {
            catalog_key(r.query)
            for r in rows
            if r.synthetic
            and synthetic
            and self.absent_cases.get(r.trace.get("traffic_case", "")) == r.query
        }
        probe = self.probe() if self.probe else None
        checked = created = 0
        steps: list[JsonSchema] = []
        for key, cluster in clusters.items():
            fid = cluster.target
            async with self.uow() as tx:
                if key not in existing and await tx.proposals.analyzed(synthetic, key):
                    continue
            queries = tuple(sorted(cluster.queries, key=lambda q: (-cluster.queries[q], q)))
            candidates: tuple[int, ...]
            if fid is not None:
                candidates = (fid,)
            elif probe is not None and not cluster.followups and key not in absent:
                candidates = await probe.candidates(queries[0])
            else:
                continue
            attempts: list[JsonSchema] = []
            winner: Recommendation | None = None
            best_gain = -1
            for target in dict.fromkeys(candidates[:3]):
                if (family := self.search.catalog.families.get(target)) is None:
                    continue
                alias = SearchAlias(queries[0], target)
                diagnosis = await self.diagnose(queries, family, use_model)
                if fid is None and diagnosis["source"] == "observed_reformulation":
                    diagnosis["source"] = "catalog_search"
                checked += 1
                evidence = (
                    await probe.inspect_candidate(alias, queries)
                    if probe
                    else await self.gate.evaluate(alias, queries)
                )
                verified = evidence is not None and evidence.get("verified", True)
                attempt = {
                    "checked_at": datetime.now(UTC).isoformat(),
                    **diagnosis,
                    "query": alias.text,
                    "family_id": target,
                    "target_name": family.name,
                    "verified": verified,
                    "verdict": "rejected",
                    "evidence": evidence,
                    "query_counts": cluster.queries,
                    "followup_count": len(cluster.followups),
                }
                attempts.append(attempt)
                if evidence is None or not verified:
                    continue
                scores = evidence.get("cluster", {})
                gain = scores.get("after", 0) - scores.get("before", 0)
                attempt["verdict"] = "passed"
                if gain > best_gain:
                    best_gain = gain
                    winner = self.proposal(alias, cluster, queries, evidence, diagnosis, synthetic)
            if winner:
                for attempt in attempts:
                    if attempt["family_id"] == winner.family_id:
                        attempt["verdict"] = "selected"
                winner.evidence["attempts"] = attempts
            steps.extend(attempts)
            async with self.uow() as tx:
                for attempt in attempts:
                    await tx.proposals.record_attempt(synthetic, key, attempt)
                if winner and key not in existing:
                    created += await tx.proposals.add_analysis(winner, key)
                await tx.commit()
        return AnalysisSummary(len(clusters), checked, created, tuple(steps))

    async def diagnose(
        self, queries: tuple[str, ...], family: SearchFamily, use_model: bool
    ) -> JsonSchema:
        started = perf_counter()
        details: JsonSchema = {"source": "rules", "reason": "rules_only", "model_calls": 0}

        def record(name: str, **detail: object) -> None:
            details.update(name=name, **detail)

        def validate(value: Diagnosis) -> Diagnosis | None:
            if (
                value.cause == "not_found"
                and value.family_id == family.id
                and value.synonym in queries
            ):
                return value
            return None

        if self.analyst is not None and use_model:
            await decide(
                "failure_analysis", self.analyst.analyze(queries, (family,)), validate, record
            )
        details["mode"] = (
            ("cached" if details.get("cached") else "live")
            if details["source"] == "model"
            else "rules"
        )
        if details["source"] == "rules":
            details["source"] = "observed_reformulation"
        details.setdefault("task_ms", round((perf_counter() - started) * 1000, 2))
        return {"cause": "not_found", "cost_rub": model_cost_rub(details), **details}

    def proposal(
        self,
        alias: SearchAlias,
        cluster: QueryCluster,
        queries: tuple[str, ...],
        evidence: JsonSchema,
        diagnosis: JsonSchema,
        synthetic: bool,
    ) -> Recommendation:
        observations = [
            {"failed_search_id": str(before), "followup_search_id": str(after), "family_id": fid}
            for before, after, fid in cluster.followups
        ]
        return Recommendation(
            kind="synonym",
            cause="not_found",
            queries=list(queries),
            search_count=sum(cluster.queries.values()),
            synonym_text=alias.text,
            family_id=alias.family_id,
            synthetic=synthetic,
            evidence={
                **evidence,
                "diagnosis": diagnosis,
                "synthetic": synthetic,
                "query_counts": cluster.queries,
                "target_name": self.search.catalog.families[alias.family_id].name,
                "observations": observations,
            },
        )
