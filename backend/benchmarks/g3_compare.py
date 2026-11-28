import gzip
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from g3_collect import DATA, ORDER, OUTPUT, digest, fixture, write
from g3_owner import compare_owner, owner_score
from v4_scoring import read_run, score_search

from app.domain.evaluation import latency
from app.domain.inference import JsonSchema

STRICT = "first_role_and_license_correct"
FAMILY = "first_family_relevant"
METRICS = (STRICT, FAMILY)


def load(path: Path) -> JsonSchema:
    raw = path.read_bytes()
    data: JsonSchema = json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)
    return data


def complete(mode: str) -> tuple[JsonSchema, list[JsonSchema]]:
    metadata = load(OUTPUT / f"{mode}.json.gz")
    raw = (OUTPUT / metadata["artifact"]).read_bytes()
    assert digest(raw) == metadata["sha256"]
    rows = [json.loads(line) for line in gzip.decompress(raw).splitlines()]
    assert [row["id"] for row in rows] == ORDER
    assert metadata["status"] == "complete" and metadata["responses"] == len(ORDER)
    assert metadata["journal_before"] == metadata["journal_after"]
    return metadata, rows


def telemetry(sample: JsonSchema, label: JsonSchema) -> JsonSchema:
    response = sample["response"]
    trace = response["trace"]
    detect, rewrite, _, _, verdict = trace["repair_steps"]
    owner = sample["id"] == ORDER[-1]
    metrics = owner_score(label, response) if owner else score_search(label, response)
    calls = trace["model_calls"]
    assert calls == rewrite["model_calls"] in {0, 1}
    assert detect["status"] == "admit" or calls == 0
    assert response["revision"] == (2 if verdict["status"] == "accepted" else 1)
    return {
        "admitted": detect["status"] == "admit",
        "gate_reasons": detect["reason"].split(","),
        "provider_calls": calls,
        "model": rewrite["model"],
        "cached": rewrite["cached"],
        "input_tokens": rewrite["input_tokens"] if calls else 0,
        "output_tokens": rewrite["output_tokens"] if calls else 0,
        "repair_ms": trace["refinement_ms"],
        "client_ms": sample["client_ms"],
        "before": verdict["output_summary"]["before"],
        "after": verdict["output_summary"]["after"],
        "verdict": verdict["status"],
        "reason": verdict["reason"],
        "metrics": metrics if owner else {key: metrics[key] for key in METRICS},
        "first_family_id": (
            metrics["first_four"][0]["family_id"]
            if owner and metrics["first_four"]
            else metrics.get("first_family_id")
        ),
    }


def token_summary(rows: list[JsonSchema]) -> JsonSchema:
    calls = [row for row in rows if row["provider_calls"]]
    return {
        "calls": len(calls),
        "models": dict(Counter(row["model"] or "unknown" for row in calls)),
        "cache_hits": sum(row["cached"] for row in rows),
        **{
            key: {
                "known_total": sum(row[key] for row in calls if row[key] is not None),
                "calls_with_known_tokens": sum(row[key] is not None for row in calls),
                "calls_with_unknown_tokens": sum(row[key] is None for row in calls),
            }
            for key in ("input_tokens", "output_tokens")
        },
    }


def summarize(rows: list[JsonSchema], owner: JsonSchema) -> JsonSchema:
    for row in rows:
        a, b = row["A"], row["B"]
        row["strict_improved"] = not a["metrics"][STRICT] and b["metrics"][STRICT]
        row["lost_metrics"] = [
            key for key in METRICS if a["metrics"][key] and not b["metrics"][key]
        ]
        row["accepted_regression"] = b["verdict"] == "accepted" and bool(row["lost_metrics"])
    admitted = [row for row in rows if row["B"]["admitted"]]
    improvements = [row["id"] for row in rows if row["strict_improved"]]
    regressions = [row["id"] for row in rows if row["accepted_regression"]]
    result = (
        "progressive_delivery"
        if len(improvements) >= 5 and not regressions and not owner["worse"]
        else "synchronous_repair"
    )
    discovery_latency = latency(row["B"]["repair_ms"] for row in admitted)
    control_latency = owner["B"]["repair_ms"] if owner["B"]["admitted"] else None
    overall_latency = latency([*(row["B"]["repair_ms"] for row in admitted), control_latency])
    return {
        "discovery_cases": len(rows),
        "owner_cases": 1,
        "first_result": {
            mode: {key: sum(row[mode]["metrics"][key] for row in rows) for key in METRICS}
            for mode in ("A", "B")
        },
        "admitted": [row["id"] for row in admitted],
        "strict_improvements": improvements,
        "accepted": [row["id"] for row in admitted if row["B"]["verdict"] == "accepted"],
        "retained_after_admit": [
            row["id"] for row in admitted if row["B"]["verdict"] == "retained"
        ],
        "skipped": [row["id"] for row in rows if not row["B"]["admitted"]],
        "accepted_regressions": regressions,
        "timeouts": [row["id"] for row in admitted if row["B"]["reason"] == "timeout"],
        "provider": {
            mode: {
                "discovery": token_summary([row[mode] for row in rows]),
                "owner": token_summary([owner[mode]]),
                "all": token_summary([*(row[mode] for row in rows), owner[mode]]),
            }
            for mode in ("A", "B")
        },
        "repair_latency_ms": {
            "discovery": asdict(discovery_latency),
            "owner": asdict(latency([control_latency])),
            "all": asdict(overall_latency),
        },
        "quality_decision": result,
        "latency_argument_for_progressive": bool(
            overall_latency.p95 is not None and overall_latency.p95 > 3000
        ),
    }


def main() -> None:
    labels, manifest, hashes = fixture()
    metadata_a, a = complete("A")
    metadata_b, b = complete("B")
    provenance = load(OUTPUT / "inputs.json")
    assert provenance["sha256"] == hashes and provenance["order"] == ORDER
    assert all(
        metadata_a["stand"][key] == metadata_b["stand"][key]
        for key in ("image", "catalog", "threads")
    )
    assert metadata_a["journal_after"] == metadata_b["journal_before"]
    archive = read_run(DATA / "v4-before/discovery.json.gz", ORDER[:-1])
    g0 = {row["id"]: row["score"] for row in archive["cases"]}
    pairs = [
        {"id": left["id"], "A": telemetry(left, label), "B": telemetry(right, label)}
        for label, left, right in zip(labels, a, b, strict=True)
    ]
    assert all(row["A"]["provider_calls"] == 0 and not row["A"]["admitted"] for row in pairs)
    control = pairs.pop()
    owner = compare_owner(control["A"]["metrics"], control["B"]["metrics"])
    summary = summarize(pairs, control)
    protected = [
        {
            "id": row["id"],
            "G0": {key: g0[row["id"]][key] for key in METRICS},
            **{mode: row[mode]["metrics"] for mode in ("A", "B")},
        }
        for row in pairs
        if row["id"] in manifest["discovery_family_regression_cases"]
    ]
    assert [row["id"] for row in protected] == manifest["discovery_family_regression_cases"]
    output = {
        "inputs": provenance,
        "runs": {
            mode: {
                "parameters": f"{mode}.json.gz",
                "responses": meta["responses"],
                "journal_before": meta["journal_before"],
                "journal_after": meta["journal_after"],
                "sha256": meta["sha256"],
            }
            for mode, meta in (("A", metadata_a), ("B", metadata_b))
        },
        "summary": summary,
        "protected": protected,
        "owner": {**owner, "telemetry": control},
        "discovery": pairs,
    }
    write(OUTPUT / "comparison.json", output)


if __name__ == "__main__":
    main()
