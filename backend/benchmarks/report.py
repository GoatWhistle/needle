import json
import re
from datetime import UTC, datetime
from pathlib import Path

from metrics import Evaluation, aggregate, compare
from observations import Engine, Inputs
from report_tables import ENGINES, GROUPS, render_report


def publish(
    evaluations: list[Evaluation],
    inputs: Inputs,
    started: datetime,
    run: int,
    model: str,
    output: Path,
    evidence: Path,
) -> None:
    groups = {
        group: [
            row
            for row in evaluations
            if group in {"overall", row.case.stratum, row.case.reference.kind}
        ]
        for group in GROUPS
    }
    summaries = {
        engine: {key: aggregate(rows, engine) for key, rows in groups.items()} for engine in ENGINES
    }
    comparisons: dict[Engine, dict[str, dict[str, object]]] = {
        engine: compare(evaluations, engine) for engine in ENGINES if engine != "smart"
    }
    summary = {
        "schema_version": 1,
        "run": run,
        "started_at": started.isoformat(),
        "completed_at": datetime.now(UTC).isoformat(),
        "model": model,
        "eval_set_sha256": inputs.eval_hash,
        "store_sha256": inputs.store_hash,
        "store_capture_date": inputs.capture_date,
        "store_region": inputs.region,
        "engines": summaries,
        "comparisons": comparisons,
        "cases": [row.detail() for row in evaluations],
    }
    markdown = render_report(evaluations, summaries, comparisons, inputs, started, run, model)
    updated = update_evidence(
        evidence.read_text(encoding="utf-8") if evidence.exists() else "", run, markdown
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(updated, encoding="utf-8")


def update_evidence(existing: str, run: int, markdown: str) -> str:
    start = f"<!-- evaluation:run-{run}:start -->"
    end = f"<!-- evaluation:run-{run}:end -->"
    block = f"{start}\n{markdown}\n{end}"
    if start in existing or end in existing:
        pattern = f"{re.escape(start)}.*?{re.escape(end)}"
        if existing.count(start) != 1 or existing.count(end) != 1:
            raise ValueError(f"invalid evidence markers for run {run}")
        updated, count = re.subn(pattern, lambda _: block, existing, flags=re.DOTALL)
        if count != 1:
            raise ValueError(f"misordered evidence markers for run {run}")
        return updated
    footer = "\n---\n\n<sub>"
    before, found, after = existing.rpartition(footer)
    if found:
        return f"{before.rstrip()}\n\n{block}\n{footer}{after}"
    return "\n\n".join(part for part in (existing.rstrip(), block) if part) + "\n"
