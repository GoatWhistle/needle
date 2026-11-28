from collections import Counter, defaultdict
from dataclasses import dataclass

from app.domain.catalog_identity import catalog_key
from app.domain.evaluation import latency
from app.domain.model_cost import model_cost_rub
from app.usecase.dto import SearchRecord


@dataclass(frozen=True, slots=True)
class FailureCluster:
    key: str
    query: str
    count: int
    absent: bool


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


def measurements(
    records: list[SearchRecord], failures: list[SearchRecord], absent_cases: dict[str, str]
) -> ActivityMeasurements:
    def absent(record: SearchRecord) -> bool:
        return (
            record.synthetic
            and absent_cases.get(record.trace.get("traffic_case", "")) == record.query
        )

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
    groups: dict[tuple[str, bool], Counter[str]] = defaultdict(Counter)
    for record in failures:
        groups[catalog_key(record.query), absent(record)][record.query] += 1
    clusters = [
        FailureCluster(key, min(counts, key=lambda q: (-counts[q], q)), counts.total(), missing)
        for (key, missing), counts in groups.items()
    ]
    return ActivityMeasurements(
        times.median,
        times.p95,
        times.sample_size,
        model_searches,
        model_measured,
        sum(costs) * 1000 / len(records) if records and len(costs) == len(records) else None,
        len(costs),
        sum(absent(r) for r in records),
        sorted(clusters, key=lambda c: (-c.count, c.query)),
    )
