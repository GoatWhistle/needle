from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Protocol

from app.domain.errors import ModelFailure
from app.domain.inference import JsonSchema
from app.domain.journal import failure
from app.domain.query_clusters import QueryCluster, SearchObservation, cluster_queries
from app.domain.search import SearchCatalog, SearchFamily
from app.domain.search_alias import SearchAlias
from app.usecase.activity import search_outcome
from app.usecase.dto import Recommendation, SearchRecord
from app.usecase.interface.proposal_check import ProposalCheck
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import FailureAnalyst


class CatalogSource(Protocol):
    @property
    def catalog(self) -> SearchCatalog: ...


@dataclass(frozen=True, slots=True)
class AnalysisSummary:
    clusters: int
    checked: int
    created: int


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
    ) -> None:
        self.uow = uow
        self.search = search
        self.gate = gate
        self.analyst = analyst

    async def execute(self, synthetic: bool, days: int) -> AnalysisSummary:
        if not 1 <= days <= 365:
            raise ValueError("Expected a lookback of 1 to 365 days")
        async with self.uow() as tx:
            rows = await tx.journal.since(datetime.now(UTC) - timedelta(days=days))
        clusters = cluster_queries(
            [observation(r) for r in rows if r.engine == "smart" and r.synthetic == synthetic]
        )
        checked = created = 0
        for key, cluster in clusters.items():
            fid = cluster.target
            if fid is None or (family := self.search.catalog.families.get(fid)) is None:
                continue
            async with self.uow() as tx:
                if await tx.proposals.analyzed(synthetic, key):
                    continue
            queries = tuple(sorted(cluster.queries, key=lambda q: (-cluster.queries[q], q)))
            alias = SearchAlias(queries[0], fid)
            diagnosis = await self.diagnose(queries, family)
            checked += 1
            evidence = await self.gate.evaluate(alias, queries)
            if evidence is None:
                continue
            proposal = self.proposal(alias, cluster, queries, evidence, diagnosis, synthetic)
            async with self.uow() as tx:
                created += await tx.proposals.add_analysis(proposal, key)
                await tx.commit()
        return AnalysisSummary(len(clusters), checked, created)

    async def diagnose(self, queries: tuple[str, ...], family: SearchFamily) -> JsonSchema:
        if self.analyst is not None:
            try:
                answer = await self.analyst.analyze(queries, (family,))
            except ModelFailure:
                pass
            else:
                diagnosis = answer.value
                if (
                    diagnosis.cause == "not_found"
                    and diagnosis.family_id == family.id
                    and diagnosis.synonym in queries
                ):
                    return {
                        "cause": "not_found",
                        "source": "model",
                        "model": answer.usage.model,
                        "cached": answer.cached,
                        "input_tokens": answer.usage.input_tokens,
                        "output_tokens": answer.usage.output_tokens,
                    }
        return {"cause": "not_found", "source": "observed_reformulation"}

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
