import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import asdict
from itertools import islice
from time import perf_counter
from typing import Protocol

from app.domain.assembly import CandidateVerdict
from app.domain.assembly import assemble as assemble_judged
from app.domain.errors import ModelFailure
from app.domain.grounding import grounded_intent, grounded_verdicts
from app.domain.inference import Usage
from app.domain.search import Hit, Intent, PlannedResults, SearchCatalog, SearchFamily
from app.usecase.interface.tasks import TaskAnswer, TaskProviders, Verdict
from app.usecase.task_execution import CacheMiss, InvalidTaskOutput, TaskTimeout


class Trace(Protocol):
    def __call__(self, name: str, **detail: object) -> None: ...


def shortlist(hits: list[Hit], catalog: SearchCatalog) -> tuple[SearchFamily, ...]:
    ids = (h.id for h in hits if h.kind == "family" and h.id in catalog.families)
    return tuple(catalog.families[i] for i in islice(dict.fromkeys(ids), 12))


async def decide[T, R](
    name: str, task: Awaitable[TaskAnswer[T]], validate: Callable[[T], R | None], trace: Trace
) -> R | None:
    started = perf_counter()
    try:
        answer = await task
    except (ModelFailure, TimeoutError) as exc:
        usage = getattr(exc, "usage", None)
        detail: dict[str, object] = (
            asdict(usage)
            if isinstance(usage, Usage)
            else {
                "model": getattr(exc, "model", None),
                "input_tokens": None,
                "output_tokens": None,
                "cost_usd": None,
            }
        )
        trace(
            name,
            task_ms=round((perf_counter() - started) * 1000, 2),
            source="rules",
            reason=(
                "cache_miss"
                if isinstance(exc, CacheMiss)
                else "timeout"
                if isinstance(exc, (TimeoutError, TaskTimeout))
                else "invalid_output"
                if isinstance(exc, InvalidTaskOutput)
                else "provider_failure"
            ),
            cached=False,
            model_calls=getattr(exc, "model_calls", 1),
            model_duration_ms=detail.pop("duration_ms", None),
            **detail,
        )
        return None
    decision = validate(answer.value)
    detail = asdict(answer.usage)
    if answer.cached:
        detail.update(input_tokens=0, output_tokens=0, cost_usd=0)
    trace(
        name,
        task_ms=round((perf_counter() - started) * 1000, 2),
        source="model" if decision is not None else "rules",
        cached=answer.cached,
        reason="accepted" if decision is not None else "ungrounded",
        model_calls=int(not answer.cached),
        model_duration_ms=detail.pop("duration_ms"),
        **detail,
    )
    return decision


async def refine(
    tasks: TaskProviders, query: str, intent: Intent, cards: tuple[SearchFamily, ...], trace: Trace
) -> Intent:
    result = await decide(
        "intent_refinement",
        tasks.intent.parse(query, intent, cards),
        lambda value: grounded_intent(query, intent, value, cards),
        trace,
    )
    return result or intent


async def judge(
    tasks: TaskProviders, query: str, intent: Intent, cards: tuple[SearchFamily, ...], trace: Trace
) -> dict[int, CandidateVerdict] | None:
    candidates = tuple(
        c
        for c in cards
        if c.available_count
        and c.id != intent.family_id
        and (not intent.vendor or c.vendor == intent.vendor)
        and (intent.category_id is None or intent.category_id == c.category_id)
    )
    if not candidates:
        return None

    def validate(values: tuple[Verdict, ...]) -> dict[int, CandidateVerdict] | None:
        return grounded_verdicts(query, candidates, ((v.family_id, v.verdict) for v in values))

    return await decide("candidate_judge", tasks.judge.judge(query, candidates), validate, trace)


async def rank_online(
    tasks: TaskProviders,
    query: str,
    intent: Intent,
    hits: list[Hit],
    catalog: SearchCatalog,
    assemble: Callable[[Intent, list[Hit], SearchCatalog], PlannedResults],
    retrieve: Callable[[Intent, str, Trace], Awaitable[list[Hit]]],
    trace: Trace,
) -> tuple[Intent, PlannedResults]:
    if intent.confidence >= 0.85 or not 0 < len(query) <= 256:
        return intent, await asyncio.to_thread(assemble, intent, hits, catalog)
    cards = shortlist(hits, catalog)
    if not cards:
        return intent, await asyncio.to_thread(assemble, intent, hits, catalog)
    if len(intent.normalized.split()) == 1:
        plan = await asyncio.to_thread(assemble, intent, hits, catalog)
        if plan.ambiguous:
            return intent, plan
    refined = await refine(tasks, query, intent, cards, trace)
    if refined.normalized != intent.normalized:
        hits = await retrieve(refined, query, trace)
        cards = shortlist(hits, catalog)
    if refined.family_id is None:
        verdicts = await judge(tasks, query, refined, cards, trace)
        if verdicts:
            return refined, await asyncio.to_thread(
                assemble_judged, refined, hits, catalog, verdicts
            )
    return refined, await asyncio.to_thread(assemble, refined, hits, catalog)
