from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass, replace
from math import fsum
from statistics import mean
from typing import Literal

from app.domain.inference import JsonSchema
from app.domain.model_cost import model_cost_rub, model_cost_usd

type Outcome = Literal["accepted", "rejected", "timeout", "error"]


@dataclass(frozen=True, slots=True)
class ModelStep:
    name: str
    model_calls: int
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    duration_ms: float | None
    cached: bool
    outcome: Outcome
    reason: str | None


@dataclass(frozen=True, slots=True)
class SearchObservation:
    id: str
    query: str
    client_ms: float
    model_called: bool
    model_calls: int
    verdict: str | None
    steps: tuple[ModelStep, ...]


def _count(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def _outcome(step: JsonSchema) -> Outcome:
    reason, status = step.get("reason"), step.get("status")
    if reason == "timeout":
        return "timeout"
    if status == "failed" or reason in {"provider_failure", "retrieval_failure", "cache_miss"}:
        return "error"
    if status == "accepted" or reason in {"grounded", "accepted"}:
        return "accepted"
    return "rejected"


def model_step(step: JsonSchema) -> ModelStep | None:
    calls = _count(step.get("model_calls"))
    cached = step.get("cached") is True
    if calls is None and "model_calls" in step:
        raise ValueError("Invalid trace model call count")
    if not calls and not cached:
        return None
    name = step.get("name", step.get("step"))
    if not isinstance(name, str):
        raise TypeError("Model step has no name")
    duration = next(
        (
            value
            for field in ("model_duration_ms", "elapsed_ms", "task_ms", "duration_ms")
            if isinstance(value := step.get(field), (float, int)) and value >= 0
        ),
        None,
    )
    return ModelStep(
        name,
        calls or 0,
        step.get("model"),
        _count(step.get("input_tokens")),
        _count(step.get("output_tokens")),
        duration,
        cached,
        _outcome(step),
        step.get("reason"),
    )


def from_trace(id_: str, query: str, trace: JsonSchema, *, client_ms: float) -> SearchObservation:
    repair: list[JsonSchema] = trace.get("repair_steps") or []
    accounting: list[JsonSchema] = trace.get("steps", repair) or []
    steps = tuple(event for step in accounting if (event := model_step(step)) is not None)
    calls = sum(step.model_calls for step in steps)
    if calls != _count(trace.get("model_calls")):
        raise ValueError(f"Trace model call count differs from model steps for {id_}")
    verdict = next(
        (entry.get("reason") for entry in repair if entry.get("step") == "verdict"),
        None,
    )
    return SearchObservation(id_, query, client_ms, bool(calls), calls, verdict, steps)


def _estimated(event: ModelStep, input_max: int | None, output_max: int | None) -> ModelStep:
    return replace(
        event,
        input_tokens=event.input_tokens
        if event.input_tokens is not None
        else (None if input_max is None else input_max * event.model_calls),
        output_tokens=event.output_tokens
        if event.output_tokens is not None
        else (None if output_max is None else output_max * event.model_calls),
    )


def _price(events: Sequence[ModelStep]) -> JsonSchema:
    amounts = [
        (event, model_cost_usd(asdict(event)), model_cost_rub(asdict(event))) for event in events
    ]
    priced = [row for row in amounts if row[1] is not None and row[2] is not None]
    return {
        "calls": sum(event.model_calls for event, _, _ in priced),
        "input_tokens": sum(event.input_tokens or 0 for event, _, _ in priced),
        "output_tokens": sum(event.output_tokens or 0 for event, _, _ in priced),
        "usd": fsum(usd or 0 for _, usd, _ in priced),
        "rub": fsum(rub or 0 for _, _, rub in priced),
    }


def _step_summary(events: list[ModelStep]) -> JsonSchema:
    model = events[0].model
    inputs = [event.input_tokens for event in events if event.input_tokens is not None]
    outputs = [event.output_tokens for event in events if event.output_tokens is not None]
    input_max, output_max = max(inputs, default=None), max(outputs, default=None)
    known = [
        event
        for event in events
        if event.input_tokens is not None and event.output_tokens is not None
    ]
    missing = [
        event for event in events if event.input_tokens is None or event.output_tokens is None
    ]
    priced = _price(known)
    imputed = _price([_estimated(event, input_max, output_max) for event in missing])
    call_count = sum(event.model_calls for event in events)
    return {
        "name": events[0].name,
        "model": model,
        "calls": call_count,
        "unknown_token_calls": sum(event.model_calls for event in missing),
        "unpriced_calls": call_count - priced["calls"] - imputed["calls"],
        "mean_input_tokens": mean(inputs) if inputs else None,
        "mean_output_tokens": mean(outputs) if outputs else None,
        "max_input_tokens": input_max,
        "max_output_tokens": output_max,
        "observed": priced,
        "imputed": imputed,
    }


def aggregate(
    cold: Sequence[SearchObservation], repeat: Sequence[SearchObservation] | None
) -> JsonSchema:
    if not cold:
        raise ValueError("No cold searches")
    if repeat is not None and [(x.id, x.query) for x in cold] != [(x.id, x.query) for x in repeat]:
        raise ValueError("Cold and repeat query lists differ")
    grouped: dict[tuple[str, str | None], list[ModelStep]] = defaultdict(list)
    for row in cold:
        for event in row.steps:
            if event.model_calls:
                grouped[(event.name, event.model)].append(event)
    steps = [_step_summary(group) for group in grouped.values()]
    calls = sum(row.model_calls for row in cold)
    triggered = sum(row.model_called for row in cold)
    unknown = sum(step["unknown_token_calls"] for step in steps)
    unpriced = sum(step["unpriced_calls"] for step in steps)
    known_usd = fsum(step["observed"]["usd"] for step in steps)
    known_rub = fsum(step["observed"]["rub"] for step in steps)
    imputed_usd = fsum(step["imputed"]["usd"] for step in steps)
    imputed_rub = fsum(step["imputed"]["rub"] for step in steps)
    total_rub = known_rub + imputed_rub
    return {
        "queries": len(cold),
        "triggered_queries": triggered,
        "triggered_share": triggered / len(cold),
        "model_calls": calls,
        "calls_per_triggered_search": calls / triggered if triggered else 0,
        "unknown_token_calls": unknown,
        "unknown_token_share": unknown / calls if calls else 0,
        "unpriced_calls": unpriced,
        "known_usd": known_usd,
        "known_rub": known_rub,
        "imputed_usd": imputed_usd,
        "imputed_rub": imputed_rub,
        "estimated_total_usd": None if unpriced else known_usd + imputed_usd,
        "estimated_total_rub": None if unpriced else total_rub,
        "estimated_rub_per_triggered_search": None
        if unpriced
        else total_rub / triggered
        if triggered
        else 0,
        "repeat_model_calls": None if repeat is None else sum(row.model_calls for row in repeat),
        "cold_cached_steps": sum(event.cached for row in cold for event in row.steps),
        "repeat_model_query_ids": None
        if repeat is None
        else [row.id for row in repeat if row.model_called],
        "steps": steps,
    }
