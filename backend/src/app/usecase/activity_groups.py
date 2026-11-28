from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

from app.domain.catalog_identity import catalog_key
from app.domain.license_constraints import parse_constraints
from app.usecase.dto import SearchRecord


@dataclass(frozen=True, slots=True)
class QueryVariant:
    key: str
    query: str
    count: int
    decoded: str | None = None


@dataclass(frozen=True, slots=True)
class IntentGroup:
    key: str
    query: str
    count: int
    variants: list[QueryVariant]


@dataclass(frozen=True, slots=True)
class DailySearches:
    day: date
    searches: int
    failed: int


def _key(row: SearchRecord) -> str:
    if row.engine != "smart" or parse_constraints(row.query).explicit:
        return catalog_key(row.query)
    family_id = row.intent.get("family_id")
    if isinstance(family_id, int) and not row.intent.get("platform"):
        return f"family:{family_id}"
    return catalog_key(row.normalized or row.query)


def _decoded(row: SearchRecord) -> str | None:
    correction = row.intent.get("corrected_query")
    if isinstance(correction, dict) and correction.get("kind") == "layout":
        decoded = correction.get("text")
        if isinstance(decoded, str) and catalog_key(decoded) != catalog_key(row.query):
            return decoded
    return None


def groups(rows: list[SearchRecord]) -> list[IntentGroup]:
    grouped: dict[str, Counter[str]] = defaultdict(Counter)
    decoded: dict[str, dict[str, str]] = defaultdict(dict)
    for row in rows:
        key = _key(row) or row.query
        grouped[key][row.query] += 1
        if reading := _decoded(row):
            decoded[key][row.query] = reading
    result = []
    for key, counts in grouped.items():
        ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
        variants = [QueryVariant(catalog_key(q), q, n, decoded[key].get(q)) for q, n in ordered]
        result.append(IntentGroup(key, variants[0].query, counts.total(), variants))
    return sorted(result, key=lambda group: (-group.count, group.query))


def daily_searches(
    rows: list[SearchRecord], failed: list[SearchRecord], start: datetime, end: datetime
) -> list[DailySearches]:
    all_days = Counter(row.created_at.astimezone(UTC).date() for row in rows)
    failed_days = Counter(row.created_at.astimezone(UTC).date() for row in failed)
    day = start.astimezone(UTC).date()
    last = end.astimezone(UTC).date()
    series = []
    while day <= last:
        series.append(DailySearches(day, all_days[day], failed_days[day]))
        day += timedelta(days=1)
    return series
