import asyncio
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import asdict, dataclass, replace
from itertools import chain, islice

from app.domain.category_intent import capable_families, contains, resolve_category_intent
from app.domain.category_results import category_results
from app.domain.category_scope import ScopeMatch
from app.domain.inference import JsonSchema
from app.domain.model_selection import ground_selection
from app.domain.normalization import normalize
from app.domain.query_reading import CatalogMap, QueryReading
from app.domain.search import Hit, Intent, PlannedResults, SearchCatalog
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import CandidateSelector, QueryReader, TaskAnswer
from app.usecase.model_candidates import candidate_cards, hit_ids, prioritize, rule_ids
from app.usecase.online_search import Trace, decide
from app.usecase.search_results import Product


@dataclass(frozen=True, slots=True)
class ModelPlan:
    planned: PlannedResults
    picks: tuple[int, ...] = ()
    fallback: str | None = None
    model_scopes: tuple[ScopeMatch, ...] = ()


class ModelSearch:
    def __init__(
        self,
        reader: QueryReader,
        selector: CandidateSelector,
        catalog: SearchCatalog,
        catalog_map: CatalogMap,
        uow: UnitOfWorkFactory,
        deadline_s: float,
    ) -> None:
        self.reader = reader
        self.selector = selector
        self.catalog = catalog
        self.catalog_map = catalog_map
        self.uow = uow
        self.deadline_s = deadline_s

    async def execute(
        self,
        query: str,
        intent: Intent,
        hits: list[Hit],
        rules: PlannedResults,
        retrieve: Callable[[Intent, str, Trace], Awaitable[list[Hit]]],
        trace: Trace,
    ) -> ModelPlan:
        deadline = asyncio.get_running_loop().time() + self.deadline_s
        reading, reason = await _call(
            "model_read", lambda: self.reader.read(query, self.catalog_map), deadline, trace
        )
        if reading is None:
            return ModelPlan(rules, fallback=reason)

        rewrite = normalize(reading.rewrite or reading.product or "")
        rewritten = []
        if rewrite and rewrite != intent.normalized:
            try:
                async with asyncio.timeout_at(deadline):
                    rewritten = await retrieve(replace(intent, normalized=rewrite), query, trace)
            except TimeoutError:
                return ModelPlan(rules, fallback="timeout")

        scoped_intent = self._read_scope(intent, query, rewrite, reading)
        scoped_plan = category_results(scoped_intent, hits + rewritten, self.catalog)
        model_scopes = scoped_intent.scopes if rule_ids(scoped_plan) else ()
        candidate_plan = scoped_plan if model_scopes else rules
        rule_families = rule_ids(candidate_plan)
        guarded = bool(
            intent.scopes
            or candidate_plan.purpose_scoped
            or candidate_plan.ambiguous
            or intent.explicit_replacement
        )
        scope_ids = () if model_scopes else self._scope_ids(intent, reading)
        original = tuple(hit_ids(hits))
        revised = tuple(hit_ids(rewritten))
        extras = dict.fromkeys(chain(islice(revised, 12), islice(original, 12), revised, original))
        vendor = intent.vendor if intent.confidence >= 0.85 else None
        if vendor:
            extras = dict.fromkeys(
                id_
                for id_ in extras
                if id_ in self.catalog.families and self.catalog.families[id_].vendor == vendor
            )
        ids = chain(
            (intent.family_id,) if intent.family_id and not intent.explicit_replacement else (),
            rule_families[:8],
            scope_ids,
            islice(extras, 16) if not guarded else (),
            rule_families[8:],
            extras if not guarded else (),
        )
        async with self.uow() as tx:
            cards = await candidate_cards(ids, self.catalog, tx.view)
        if not cards:
            trace("model_select", skipped="no_candidates", model_calls=0)
            return ModelPlan(rules, fallback="no_candidates")
        card_ids = {card.id for card in cards}
        trace("model_candidates", candidates=len(cards), candidate_ids=[card.id for card in cards])
        selection, reason = await _call(
            "model_select", lambda: self.selector.select(query, reading, cards), deadline, trace
        )
        if selection is None:
            return ModelPlan(rules, fallback=reason)
        grounded = ground_selection(selection, card_ids)
        trace(
            "ground", selected_ids=list(grounded.ids), dropped=[asdict(p) for p in grounded.dropped]
        )
        if not grounded.ids:
            return ModelPlan(rules, fallback="ungrounded")
        eligible = set(rule_families) if guarded else card_ids
        picks = tuple(id_ for id_ in grounded.ids if id_ in eligible)
        if not picks:
            return ModelPlan(rules, fallback="ungrounded")
        pinned = (
            intent.family_id
            if intent.confidence >= 0.85
            and intent.family_id in rule_families
            and intent.family_id in card_ids
            and not intent.explicit_replacement
            else None
        )
        ordering = tuple(dict.fromkeys((pinned, *picks))) if pinned is not None else picks
        planned = prioritize(
            candidate_plan,
            ordering,
            card_ids,
            self.catalog,
            guarded=guarded,
            fill_ids=set(rule_families)
            if pinned is not None or intent.dictionary_form
            else self._named_product_fill(reading, picks, rule_families),
        )
        return ModelPlan(planned, picks, model_scopes=model_scopes)

    def _read_scope(
        self, intent: Intent, query: str, rewrite: str, reading: QueryReading
    ) -> Intent:
        if (
            intent.scopes
            or intent.family_id is not None
            or intent.explicit_replacement
            or not (reading.task and rewrite)
        ):
            return replace(intent, scopes=())
        matches = resolve_category_intent(query, rewrite, self.catalog, vendor=intent.vendor)
        if len(matches) == 1 and matches[0].id == reading.task:
            return replace(intent, scopes=matches)
        return replace(intent, scopes=())

    def _named_product_fill(
        self, reading: QueryReading, picks: tuple[int, ...], rule_ids: tuple[int, ...]
    ) -> set[int]:
        if not (reading.vendor and reading.product):
            return set(rule_ids)
        product = normalize(reading.product)

        def matches(id_: int) -> bool:
            family = self.catalog.families[id_]
            return family.vendor == reading.vendor and contains(normalize(family.name), product)

        return (
            {id_ for id_ in rule_ids if matches(id_)} if any(map(matches, picks)) else set(rule_ids)
        )

    def _scope_ids(self, intent: Intent, reading: QueryReading) -> tuple[int, ...]:
        if intent.scopes or not reading.task or intent.explicit_replacement:
            return ()
        match = ScopeMatch(reading.task, None, None, None, "", intent.vendor or reading.vendor)
        return capable_families(match, self.catalog)[:12]


async def _call[T](
    name: str,
    run: Callable[[], Awaitable[TaskAnswer[T]]],
    deadline: float,
    trace: Trace,
) -> tuple[T | None, str]:
    reason = "timeout"
    if asyncio.get_running_loop().time() >= deadline:
        trace(name, skipped="deadline", reason=reason, model_calls=0)
        return None, reason

    def record(name: str, **detail: object) -> None:
        nonlocal reason
        reason = str(detail.get("reason"))
        if reason == "ungrounded":
            reason = "abstain"
            detail["reason"] = reason
        trace(name, **detail)

    async def bounded() -> TaskAnswer[T]:
        async with asyncio.timeout_at(deadline):
            return await run()

    def accept(value: T) -> T | None:
        return None if getattr(value, "abstain", False) else value

    result = await decide(name, bounded(), accept, record)
    return result, reason


def trace_model_result(plan: ModelPlan, products: Iterable[Product], trace: Trace) -> JsonSchema:
    if not plan.picks:
        return {"model_fallback": plan.fallback}
    priced = [p.family_id for p in products if p.available and p.role != "requested"]
    selected = [id_ for id_ in priced if id_ in plan.picks]
    trace("model_grounded_results", not_shown_ids=[id_ for id_ in plan.picks if id_ not in priced])
    return {
        "model_fallback": None if selected else "ungrounded",
        "model_selected_ids": selected,
        "model_fill_ids": [id_ for id_ in priced if id_ not in plan.picks],
    }
