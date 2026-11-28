from collections import Counter, defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from app.domain.catalog_identity import catalog_key
from app.domain.category_scope import ScopeMatch
from app.domain.evaluation import latency
from app.domain.jargon import ProductLine
from app.domain.model_cost import model_cost_rub
from app.domain.search import Intent
from app.usecase.assortment_record import GapDecision, GapOutcome
from app.usecase.category_evidence import scope_absence
from app.usecase.dto import SearchRecord


@dataclass(frozen=True, slots=True)
class FailureCluster:
    key: str
    query: str
    count: int
    absent: bool
    outcome: GapOutcome | None = None


@dataclass(frozen=True, slots=True)
class ActivityMeasurements:
    p50_ms: float | None
    p95_ms: float | None
    latency_measured: int
    model_searches: int
    model_measured: int
    cost_per_thousand_rub: float | None
    cost_measured: int
    absent_searches: int
    clusters: list[FailureCluster]


def absent_search(row: SearchRecord, decisions: Mapping[str, GapDecision]) -> bool:
    if row.engine != "smart":
        return False
    if decision := decisions.get(catalog_key(row.query)):
        return decision.outcome == "absent_in_feed"
    scopes = row.intent.get("scopes")
    if not isinstance(scopes, (list, tuple)) or len(scopes) != 1:
        return False
    match = scopes[0]
    if not isinstance(match, dict) or not isinstance(match.get("id"), str):
        return False
    raw_line = match.get("line")
    line = ProductLine(**raw_line) if isinstance(raw_line, dict) else None
    scope = ScopeMatch(
        match["id"], None, None, None, "", missing_name=match.get("missing_name"), line=line
    )
    evidence = scope_absence(
        Intent(normalized=row.normalized, scopes=(scope,)), row.available_count
    )
    return evidence is not None and evidence.kind == "absent"


def measurements(
    records: list[SearchRecord], failures: list[SearchRecord], decisions: Mapping[str, GapDecision]
) -> ActivityMeasurements:
    times = latency(r.trace.get("duration_ms") for r in records)
    costs: list[float] = []
    model_searches = model_measured = 0
    for record in records:
        calls = record.trace.get("model_calls")
        if not isinstance(calls, int):
            continue
        model_measured += 1
        model_searches += calls > 0
        if not calls:
            costs.append(0)
            continue
        steps = [s for s in record.trace.get("steps", []) if s.get("model_calls", 0) > 0]
        amounts = [model_cost_rub(s) for s in steps]
        if sum(s["model_calls"] for s in steps) == calls and None not in amounts:
            costs.append(sum(v for v in amounts if v is not None))
    groups: dict[str, Counter[str]] = defaultdict(Counter)
    absent_queries = Counter(
        catalog_key(row.query) for row in records if absent_search(row, decisions)
    )
    for row in failures:
        key = catalog_key(row.query)
        if key:
            groups[key][row.query] += 1
    clusters = [
        FailureCluster(
            key,
            min(counts, key=lambda q: (-counts[q], q)),
            counts.total(),
            key in absent_queries,
            decisions[key].outcome if key in decisions else None,
        )
        for key, counts in groups.items()
    ]
    return ActivityMeasurements(
        times.median,
        times.p95,
        times.sample_size,
        model_searches,
        model_measured,
        sum(costs) * 1000 / len(records) if records and len(costs) == len(records) else None,
        len(costs),
        absent_queries.total(),
        sorted(clusters, key=lambda c: (-c.count, c.query)),
    )
