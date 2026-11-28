import gzip
import json
from datetime import datetime
from pathlib import Path

from app.usecase.evaluation_reports import EngineMeasurement, EvaluationRun, MeasuredShare


class PublishedReports:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def published(self) -> list[EvaluationRun]:
        reports = [self._read(path) for path in self._directory.glob("run-*.json")]
        for sequence, label, directory in (
            (7, "J4", "jargon-v1-after"),
            (8, "V5", "plan-v5-after"),
        ):
            if (archive := self._directory / directory / "original.json.gz").is_file():
                reports.append(self._rules_report(archive, sequence, label))
        return reports

    def _rules_report(self, path: Path, sequence: int, label: str) -> EvaluationRun:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            data = json.load(stream)
        summary = data["summary"]
        measured = len(data["cases"])
        first = summary["first_family_relevant"]
        missing = MeasuredShare(0, 0)
        smart = EngineMeasurement(
            "smart",
            measured,
            MeasuredShare(first["correct"], first["scored"]),
            missing,
            missing,
            MeasuredShare(summary["shown_histogram"].get("0", 0), measured),
        )
        return EvaluationRun(
            sequence,
            datetime.fromisoformat(data["finished_at"]),
            "BGE-M3",
            [smart],
            "rules",
            label,
        )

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
            report["run"],
            datetime.fromisoformat(report["completed_at"]),
            report["model"],
            engines,
            "rules" if report["run"] in {1, 3} else "model",
        )
