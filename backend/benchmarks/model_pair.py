import json
from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from pathlib import Path

from metrics import METRICS, Score
from observations import Case, Inputs


@dataclass(frozen=True, slots=True)
class Task:
    name: str
    source: str
    reason: str
    calls: int
    cached: bool
    input_tokens: int | None
    output_tokens: int | None
    elapsed_ms: float | None


@dataclass(frozen=True, slots=True)
class Sample:
    case: Case
    score: Score
    status: str
    mode: str | None
    calls: int | None
    steps: tuple[Task, ...]


@dataclass(frozen=True, slots=True)
class Run:
    number: int
    started: datetime
    samples: tuple[Sample, ...]


def count(value: object) -> int | None:
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError(f"Invalid counter: {value!r}")
    return value


def task(row: dict[str, object]) -> Task:
    name, source, reason = row["name"], row["source"], row["reason"]
    cached, calls = row["cached"], count(row["model_calls"])
    elapsed = row["task_ms"]
    if not isinstance(name, str) or not isinstance(source, str) or not isinstance(reason, str):
        raise TypeError("Invalid task identity")
    if not isinstance(cached, bool) or calls is None or (cached and calls > 0):
        raise ValueError("Inconsistent task cache/call accounting")
    if source not in {"rules", "model"} or (source == "model") != (reason == "accepted"):
        raise ValueError("Inconsistent task decision source")
    if elapsed is not None and (
        not isinstance(elapsed, (int, float)) or not isfinite(elapsed) or elapsed < 0
    ):
        raise ValueError("Invalid task latency")
    return Task(
        name,
        source,
        reason,
        calls,
        cached,
        count(row["input_tokens"]),
        count(row["output_tokens"]),
        elapsed,
    )


def read_run(path: Path, inputs: Inputs, number: int) -> Run:
    data = json.loads(path.read_text())
    if (
        data["run"] != number
        or data["eval_set_sha256"] != inputs.eval_hash
        or data["store_sha256"] != inputs.store_hash
    ):
        raise ValueError(f"{path.name}: run or input hashes differ")
    samples = []
    for case, row in zip(inputs.cases, data["cases"], strict=True):
        if (row["id"], row["query"]) != (case.id, case.query):
            raise ValueError(f"{path.name}: case order or query differs at {case.id}")
        result = row["engines"]["smart"]
        status = result["status"]
        if status not in {"ok", "http_error", "request_error", "response_error"}:
            raise ValueError(f"{case.id}: unknown search status {status!r}")
        score = Score(**{m.key: result[m.key] for m in METRICS})
        for m in METRICS:
            value = m.read(score)
            if status != "ok" or not m.eligible(case):
                valid = value is None
            elif m.slots == 1:
                valid = type(value) is bool
            else:
                valid = type(value) is int and 0 <= value <= m.slots
            if not valid:
                raise ValueError(f"{case.id}: invalid {m.key}")
        steps = tuple(task(step) for step in result["model_steps"])
        calls, mode = count(result["model_calls"]), result["model_mode"]
        if status == "ok":
            if calls != sum(step.calls for step in steps) or mode not in {
                "rules",
                "cache_only",
                "live",
            }:
                raise ValueError(f"{case.id}: incomplete model call trace")
            if number == 3 and (steps or mode != "rules"):
                raise ValueError(f"{case.id}: unexpected language task during rules run")
        elif calls is not None or steps or mode is not None:
            raise ValueError(f"{case.id}: unexpected trace for failed search")
        samples.append(Sample(case, score, status, mode, calls, steps))
    return Run(number, datetime.fromisoformat(data["started_at"]), tuple(samples))
