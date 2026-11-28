import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import asdict, replace
from time import perf_counter

from app.domain.inference import JsonSchema
from app.domain.search import Intent, SearchCatalog
from app.usecase.interface.tasks import QueryRewriter
from app.usecase.repair_evidence import Evidence, stage
from app.usecase.search_results import SearchResult
from app.usecase.task_execution import CacheMiss, TaskFailure, TaskTimeout, track_attempt

_STEPS = (
    ("detect", "assess_quality"),
    ("rewrite", "query_rewriter"),
    ("retrieve", "hybrid_retrieval"),
    ("check_fit", "catalog_and_sku"),
    ("verdict", "compare_verified_results"),
)


def _steps(reason: str) -> list[JsonSchema]:
    return [
        {
            "step": name,
            "status": "skipped",
            "tool": tool,
            "input_summary": {},
            "output_summary": {},
            "family_ids": [],
            "reason": reason,
            "elapsed_ms": 0.0,
            "origin": "rules",
            "model": None,
            "cached": False,
            "input_tokens": None,
            "output_tokens": None,
            "model_calls": 0,
        }
        for name, tool in _STEPS
    ]


def _elapsed(started: float) -> float:
    return round((perf_counter() - started) * 1000, 2)


class SearchRepair:
    def __init__(self, catalog: SearchCatalog, rewriter: QueryRewriter | None) -> None:
        self.catalog = catalog
        self.rewriter = rewriter

    def prepare(self, initial: SearchResult, *, enabled: bool) -> SearchResult:
        start = perf_counter()
        enabled = (
            enabled
            and self.rewriter is not None
            and initial.engine == "smart"
            and not initial.trace.get("literal")
        )
        evidence = Evidence.read(initial, self.catalog)
        quality = evidence.quality(initial, self.catalog, enabled)
        reason = ",".join(quality.reasons)
        steps = _steps("pending" if quality.eligible else reason)
        steps[0].update(
            status="admit" if quality.eligible else "skip",
            reason=reason,
            elapsed_ms=_elapsed(start),
            family_ids=list(quality.verified_ids),
            input_summary={"scopes": evidence.scopes, "supplier": evidence.original.vendor},
            output_summary={
                "visible": quality.visible,
                "priced_matches": quality.priced_matches,
                "scope_conflict": quality.scope_conflict,
                "blocked_edit_unresolved": quality.blocked_edit_unresolved,
                "all_planned_unavailable": quality.all_planned_unavailable,
            },
        )
        steps[-1].update(
            status="pending" if quality.eligible else "retained",
            output_summary={"before": list(quality.score), "after": None},
        )
        return replace(
            initial,
            refinement_state="eligible" if quality.eligible else "unavailable",
            trace={**initial.trace, "repair_steps": steps},
        )

    async def run(
        self,
        initial: SearchResult,
        rerun: Callable[[Intent], Awaitable[SearchResult]],
        *,
        deadline_s: float,
    ) -> SearchResult:
        if initial.refinement_state != "eligible" or self.rewriter is None:
            return initial
        started = perf_counter()
        evidence = Evidence.read(initial, self.catalog)
        before = evidence.quality(initial, self.catalog, True)
        steps = [dict(step) for step in initial.trace["repair_steps"]]
        rewrite, retrieve, check, verdict = steps[1:]
        after = None
        published = initial
        reason = "timeout"
        active = rewrite
        step_start = perf_counter()
        if deadline_s > 0:
            try:
                async with asyncio.timeout_at(
                    asyncio.get_running_loop().time() + max(0, deadline_s - (step_start - started))
                ):
                    rewrite.update(
                        origin="model",
                        model_calls=1,
                        input_summary={"query": initial.query, "scopes": list(evidence.scopes)},
                        family_ids=[f.id for f in evidence.cards],
                    )
                    with track_attempt() as attempt:
                        try:
                            answer = await self.rewriter.rewrite(
                                initial.query, evidence.original, evidence.scopes, evidence.cards
                            )
                        finally:
                            if attempt.model is not None:
                                rewrite.update(model_calls=attempt.calls, model=attempt.model)
                                if attempt.usage:
                                    rewrite.update(**asdict(attempt.usage))
                    rewrite.update(
                        **asdict(answer.usage),
                        cached=answer.cached,
                        model_calls=int(not answer.cached),
                        elapsed_ms=_elapsed(step_start),
                        output_summary=asdict(answer.value) if answer.value else {},
                    )
                    intent = (
                        evidence.ground(initial.query, answer.value, self.catalog)
                        if answer.value
                        else None
                    )
                    reason = "abstained" if answer.value is None else "ungrounded"
                    rewrite.update(
                        status="accepted" if intent else "rejected",
                        reason="grounded" if intent else reason,
                    )
                    if intent is not None:
                        active = retrieve
                        step_start = perf_counter()
                        candidate = await rerun(intent)
                        channels = stage(candidate, "hybrid_retrieval")
                        before_ids = stage(initial, "hybrid_retrieval").get("fused_ids", [])
                        after_ids = channels.get("fused_ids", [])
                        retrieve.update(
                            status="completed",
                            reason="reranked",
                            elapsed_ms=_elapsed(step_start),
                            family_ids=after_ids[:12],
                            input_summary={"query": intent.normalized, "before": before_ids[:12]},
                            output_summary={
                                "after": after_ids[:12],
                                "omitted": [i for i in before_ids if i not in after_ids][:12],
                                **{k: channels.get(k) for k in ("lexical", "semantic", "fused")},
                            },
                        )
                        active = check
                        step_start = perf_counter()
                        after = evidence.quality(candidate, self.catalog, True)
                        check.update(
                            status="completed",
                            reason="original_constraints",
                            elapsed_ms=_elapsed(step_start),
                            family_ids=list(after.verified_ids),
                            input_summary={"original_query": initial.query},
                            output_summary={
                                "mismatched_positions": sorted(after.mismatches),
                                "selected_positions": [
                                    p.position_id for g in candidate.groups for p in g.products
                                ],
                                "visible": after.visible,
                                "priced_matches": after.priced_matches,
                            },
                        )
                        loses_lead = bool(
                            before.supported_first
                            and before.verified_ids
                            and before.verified_ids[0] not in after.verified_ids
                        )
                        if after.mismatches - before.mismatches:
                            reason = "new_mismatch"
                        elif loses_lead:
                            reason = "verified_lead_lost"
                        elif after.score > before.score:
                            reason = "strict_improvement"
                            published = candidate
                        else:
                            reason = "no_improvement"
                        if perf_counter() - started >= deadline_s:
                            raise TimeoutError
            except Exception as exc:  # noqa: BLE001 -- preserve the journalled first version on adapter failures
                reason = (
                    "timeout"
                    if isinstance(exc, (TimeoutError, TaskTimeout))
                    else "cache_miss"
                    if isinstance(exc, CacheMiss)
                    else "provider_failure"
                    if active is rewrite
                    else "retrieval_failure"
                )
                active.update(status="failed", reason=reason, elapsed_ms=_elapsed(step_start))
                if isinstance(exc, TaskFailure):
                    rewrite.update(model_calls=exc.model_calls, model=exc.model)
                    if exc.usage:
                        rewrite.update(**asdict(exc.usage))
                published = initial
        accepted = published is not initial
        for step in steps[1:-1]:
            if step["status"] == "skipped":
                step["reason"] = reason
        verdict.update(
            status="accepted" if accepted else "retained",
            reason=reason,
            output_summary={
                "before": list(before.score),
                "after": list(after.score) if after else None,
            },
        )
        duration = _elapsed(started)
        accounting = dict(rewrite, name="query_rewrite", source=rewrite["origin"])
        trace = {
            **initial.trace,
            **published.trace,
            "steps": [*published.trace.get("steps", []), accounting],
            "repair_steps": steps,
            "model_calls": rewrite["model_calls"],
            "model_mode": initial.trace.get("model_mode", "rules"),
            "refinement_ms": duration,
            "duration_ms": initial.trace.get("duration_ms", 0) + duration,
        }
        return replace(
            published,
            search_id=initial.search_id,
            session_id=initial.session_id,
            query=initial.query,
            corrected_query=initial.corrected_query,
            revision=2 if accepted else 1,
            refinement_state="accepted" if accepted else "retained",
            trace=trace,
        )
