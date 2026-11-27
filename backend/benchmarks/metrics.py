from collections.abc import Callable
from dataclasses import asdict, dataclass

from observations import Case, Engine, Observation

from app.domain.evaluation import (
    available_families,
    clarification_matches,
    four_available,
    latency,
    precision_at_4,
    ratio,
    reference_first,
)


@dataclass(frozen=True, slots=True)
class Score:
    reference_first: bool | None = None
    precision_at_4: int | None = None
    four_available: bool | None = None
    empty: bool | None = None
    clarification: bool | None = None


@dataclass(frozen=True, slots=True)
class Evaluation:
    case: Case
    observations: dict[Engine, Observation]
    scores: dict[Engine, Score]

    def detail(self) -> dict[str, object]:
        return {
            "id": self.case.id,
            "query": self.case.query,
            "stratum": self.case.stratum,
            "reference": {
                "kind": self.case.reference.kind,
                "family_ids": sorted(self.case.reference.family_ids),
                "category_id": self.case.reference.category_id,
                "vendor_slug": self.case.reference.vendor_slug,
            },
            "acceptable_family_ids": sorted(self.case.acceptable),
            "clarification_groups": self.case.clarifications,
            "engines": {
                engine: {
                    **asdict(observation),
                    **asdict(self.scores[engine]),
                    "known_available_families": (
                        available_families(observation.cards)
                        if observation.status == "ok"
                        else None
                    ),
                    "available_count_mismatch": (
                        observation.reported_available is not None
                        and observation.reported_available != available_families(observation.cards)
                    ),
                    "shortfall_marked": (
                        any(group.shortfall > 0 for group in observation.groups)
                        if observation.reported_available is not None
                        else None
                    ),
                }
                for engine, observation in self.observations.items()
            },
        }


def score(case: Case, observation: Observation) -> Score:
    if observation.status != "ok":
        return Score()
    cards = observation.cards
    expected = frozenset(group["category_id"] for group in case.clarifications)
    clarified = None
    if expected and observation.ambiguous is not None:
        clarified = observation.ambiguous and clarification_matches(
            expected, (group.category_id for group in observation.groups)
        )
    return Score(
        reference_first(
            case.reference,
            cards,
            first_category=observation.first_category,
            category_vendor=observation.category_vendor,
        ),
        precision_at_4(cards, case.acceptable),
        four_available(cards),
        not cards,
        clarified,
    )


@dataclass(frozen=True, slots=True)
class Metric:
    key: str
    label: str
    read: Callable[[Score], int | None]
    eligible: Callable[[Case], bool]
    slots: int = 1
    direction: int = 1


METRICS = (
    Metric(
        "reference_first",
        "Эталон первым",
        lambda score: score.reference_first,
        lambda case: case.reference.kind in {"family", "vendor", "category"},
    ),
    Metric(
        "precision_at_4",
        "Точность @4",
        lambda score: score.precision_at_4,
        lambda case: bool(case.acceptable),
        slots=4,
    ),
    Metric("four_available", "≥4 доступных", lambda score: score.four_available, lambda _: True),
    Metric("empty", "Пусто", lambda score: score.empty, lambda _: True, direction=-1),
    Metric(
        "clarification",
        "Уточнения",
        lambda score: score.clarification,
        lambda case: bool(case.clarifications),
    ),
)


def aggregate(evaluations: list[Evaluation], engine: Engine) -> dict[str, object]:
    observations = [row.observations[engine] for row in evaluations]
    result: dict[str, object] = {
        "observed": sum(row.status == "ok" for row in observations),
        "total": len(observations),
        "unmapped_cards": sum(row.unmapped_cards for row in observations),
        "latency_ms": asdict(latency(row.latency_ms for row in observations)),
        "scenario_latency_ms": asdict(latency(row.trace_ms for row in observations)),
        "model_calls": sum(row.model_calls or 0 for row in observations)
        if any(row.model_calls is not None for row in observations)
        else None,
    }
    for metric in METRICS:
        eligible = [row for row in evaluations if metric.eligible(row.case)]
        result[metric.key] = asdict(
            ratio(
                (metric.read(row.scores[engine]) for row in eligible),
                len(eligible),
                slots=metric.slots,
            )
        )
    return result


def compare(evaluations: list[Evaluation], engine: Engine) -> dict[str, dict[str, object]]:
    result: dict[str, dict[str, object]] = {}
    for metric in METRICS:
        changes = []
        regressions = []
        for row in evaluations:
            smart = metric.read(row.scores["smart"])
            baseline = metric.read(row.scores[engine])
            if smart is None or baseline is None:
                continue
            change = smart - baseline
            changes.append(change)
            if change * metric.direction < 0:
                regressions.append(row.case.id)
        result[metric.key] = {
            "paired_cases": len(changes),
            "delta": sum(changes) / (len(changes) * metric.slots) if changes else None,
            "regressions": regressions,
        }
    return result
