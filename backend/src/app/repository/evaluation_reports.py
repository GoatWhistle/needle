import json
from datetime import datetime
from pathlib import Path

from app.usecase.evaluation_reports import EngineMeasurement, EvaluationRun, MeasuredShare


class PublishedReports:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def published(self) -> list[EvaluationRun]:
        return [self._read(path) for path in self._directory.glob("run-*.json")]

    def _read(self, path: Path) -> EvaluationRun:
        report = json.loads(path.read_text(encoding="utf-8"))
        engines = []
        for engine, strata in report["engines"].items():
            overall = strata["overall"]
            shares = {
                key: MeasuredShare(overall[key]["numerator"], overall[key]["denominator"])
                for key in ("reference_first", "four_available", "precision_at_4", "empty")
            }
            engines.append(EngineMeasurement(engine, overall["observed"], **shares))
        return EvaluationRun(
            report["run"], datetime.fromisoformat(report["completed_at"]), report["model"], engines
        )
