import gzip
import json
from collections import Counter
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

from app.domain.inference import JsonSchema
from app.domain.model_cost import model_cost_rub, model_cost_usd
from app.domain.model_usage import aggregate, from_trace, model_step

G3 = Path("backend/data/evaluation/v4-g3")
ANALYST = Path("backend/data/evaluation/analyst-run-6.json")
ENRICHMENT = Path("backend/data/enrichment/catalog-v1.json.gz")


def g3_reference(root: Path) -> JsonSchema:
    archive = root / G3
    manifest = json.loads((archive / "inputs.json").read_text())
    with gzip.open(archive / "B.json.gz", "rt", encoding="utf-8") as stream:
        metadata = json.load(stream)
    path = archive / "B.jsonl.gz"
    checksum = sha256(path.read_bytes()).hexdigest()
    if metadata["status"] != "complete" or metadata["sha256"] != checksum:
        raise ValueError("G3 B archive is incomplete or differs from its manifest")
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        rows = [json.loads(line) for line in stream]
    if [row["id"] for row in rows] != manifest["order"] or len(rows) != 47:
        raise ValueError("G3 B archive has an unexpected query order")
    selected = rows[:46]
    if [row["id"] for row in selected] != [f"P{i:02d}" for i in range(1, 47)]:
        raise ValueError("Expected G3 discovery IDs P01–P46")
    cold = [
        from_trace(
            row["id"],
            row["response"]["query"],
            row["response"]["trace"],
            client_ms=row["client_ms"],
        )
        for row in selected
    ]
    summary = aggregate(cold, None)
    estimate = summary["estimated_total_usd"]
    return {
        "archive": str(G3 / path.name),
        "sha256": checksum,
        "commit": manifest["build_source_commit"],
        "date": manifest["date_msk"],
        "excluded": [rows[-1]["id"], "infra-failure-01"],
        "settings": metadata["stand"],
        "summary": summary,
        "known_usd_per_thousand": summary["known_usd"] / len(cold) * 1_000,
        "estimated_usd_per_thousand": None if estimate is None else estimate / len(cold) * 1_000,
        "cold": [asdict(row) for row in cold],
    }


def background(root: Path) -> JsonSchema:
    analyst = json.loads((root / ANALYST).read_text(encoding="utf-8"))
    steps = [event for row in analyst["steps"] if (event := model_step(row)) is not None]
    with gzip.open(root / ENRICHMENT, "rt", encoding="utf-8") as stream:
        enriched = json.load(stream)
    methods = Counter(row["enriched_by"] for row in enriched["families"])
    if methods.keys() != {"feed-extractive-v1"}:
        raise ValueError("Enrichment snapshot needs model usage for non-extractive rows")
    costs_rub = [model_cost_rub(asdict(step)) for step in steps]
    costs_usd = [model_cost_usd(asdict(step)) for step in steps]
    return {
        "analyst": {
            "source": str(ANALYST),
            "clusters": analyst["clusters"],
            "checked": analyst["checked"],
            "calls": sum(step.model_calls for step in steps),
            "input_tokens": sum(step.input_tokens or 0 for step in steps),
            "output_tokens": sum(step.output_tokens or 0 for step in steps),
            "unknown_token_calls": sum(
                step.model_calls
                for step in steps
                if step.input_tokens is None or step.output_tokens is None
            ),
            "rub_per_run": None if None in costs_rub else sum(x or 0 for x in costs_rub),
            "usd_per_run": None if None in costs_usd else sum(x or 0 for x in costs_usd),
            "runs_per_month": 4,
            "trigger": "The search owner starts four manual investigations per modeled month.",
            "steps": [asdict(step) for step in steps],
        },
        "enrichment": {
            "source": str(ENRICHMENT),
            "methods": dict(methods),
            "families": methods.total(),
            "calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "unknown_token_calls": 0,
            "rub_per_run": model_cost_rub({"model_calls": 0}),
            "usd_per_run": model_cost_usd({"model_calls": 0}),
            "runs_per_month": 1,
            "trigger": "The catalog maintainer starts one rules-based pass after a monthly feed update.",
            "steps": [],
        },
    }
