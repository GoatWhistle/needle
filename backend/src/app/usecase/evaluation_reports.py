from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol


@dataclass(frozen=True, slots=True)
class MeasuredShare:
    numerator: int
    denominator: int


@dataclass(frozen=True, slots=True)
class EngineMeasurement:
    engine: str
    observed: int
    reference_first: MeasuredShare
    four_available: MeasuredShare
    precision_at_4: MeasuredShare
    empty: MeasuredShare


@dataclass(frozen=True, slots=True)
class EvaluationRun:
    run: int
    completed_at: datetime
    model: str
    engines: list[EngineMeasurement]
    mode: Literal["rules", "model"] | None = None
    label: str | None = None


class EvaluationReports(Protocol):
    def published(self) -> list[EvaluationRun]: ...


class ListEvaluationRuns:
    def __init__(self, reports: EvaluationReports) -> None:
        self._reports = reports

    def execute(self) -> list[EvaluationRun]:
        return sorted(self._reports.published(), key=lambda report: (report.completed_at, report.run), reverse=True)
