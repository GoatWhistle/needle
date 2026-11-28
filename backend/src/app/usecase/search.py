import asyncio
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from time import perf_counter
from typing import Literal
from uuid import UUID, uuid4

from app.domain.errors import ProfileNotFound
from app.domain.inference import JsonSchema
from app.domain.license_constraints import LicenseConstraints, parse_constraints
from app.domain.retrieval import baseline_results, reciprocal_rank
from app.domain.search import Hit, Intent, PlannedResults, SearchCatalog
from app.domain.search_alias import SearchAlias
from app.usecase.buyer_context import BuyerContext
from app.usecase.category_evidence import scope_absence, suggestion_ids, trace_scope
from app.usecase.dto import Customer
from app.usecase.fill_trace import fill_trace
from app.usecase.interface import Embeddings
from app.usecase.interface.index import SuggestionIndex, TextIndex, VectorIndex
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import TaskProviders
from app.usecase.license_selection import license_groups
from app.usecase.merchandising import Merchandising
from app.usecase.model_search import ModelPlan, ModelSearch, trace_model_result
from app.usecase.online_search import Trace, rank_online
from app.usecase.search_intent import resolve_intent
from app.usecase.search_results import Product, SearchResult
from app.usecase.shopper_groups import shopper_groups


class Search:
    def __init__(
        self,
        catalog: SearchCatalog,
        lexical: TextIndex,
        baseline: TextIndex,
        vectors: VectorIndex,
        suggestions: SuggestionIndex,
        encoder: Embeddings,
        uow: UnitOfWorkFactory,
        infer: Callable[[str, SearchCatalog], Intent],
        assemble: Callable[[Intent, list[Hit], SearchCatalog], PlannedResults],
        *,
        tasks: TaskProviders | None = None,
        cache_only: bool = False,
        model_search: ModelSearch | None = None,
    ) -> None:
        self.tasks = tasks
        self.model_search = model_search
        self.cache_only = cache_only
        self.catalog = catalog
        self.lexical = lexical
        self.baseline = baseline
        self.vectors = vectors
        self.suggestions = suggestions
        self.encoder = encoder
        self.uow = uow
        self.infer = infer
        self.assemble = assemble
        self.display = Merchandising(catalog)

    async def profiles(self) -> list[Customer]:
        async with self.uow() as tx:
            return await tx.customers.demo_profiles()

    async def execute(
        self,
        query: str,
        session_id: UUID,
        *,
        engine: Literal["smart", "baseline"] = "smart",
        synthetic: bool = False,
        customer_id: int | None = None,
        log: bool = True,
        use_model: bool = True,
        literal: bool = False,
        preview_alias: SearchAlias | None = None,
        benchmark_constraints: LicenseConstraints | None = None,
    ) -> SearchResult:
        if preview_alias is not None and log:
            raise ValueError("A synonym preview must be evaluated without journal writes")
        steps: list[JsonSchema] = []
        started = previous = perf_counter()

        def trace(name: str, **detail: object) -> None:
            nonlocal previous
            now = perf_counter()
            steps.append(
                {
                    "name": name,
                    "source": "rules",
                    "duration_ms": round((now - previous) * 1000, 2),
                    **detail,
                }
            )
            previous = now

        customer = None
        if customer_id is not None:
            async with self.uow() as tx:
                customer = await tx.customers.demo_profile(customer_id)
            if customer is None:
                raise ProfileNotFound()
        smart = engine == "smart" and not literal
        model_enabled = use_model and self.tasks is not None and smart
        commercial_enabled = smart and use_model and self.model_search is not None
        model_plan: ModelPlan | None = None
        correction = None
        constraints = LicenseConstraints()
        if not smart:
            intent = Intent(normalized=query)
            hits = await asyncio.to_thread(self.baseline.search, query, 24)
            planned = baseline_results(hits, self.catalog)
            trace("literal_bm25" if literal else "baseline_bm25", candidates=len(hits))
        else:
            constraints = (
                benchmark_constraints
                if benchmark_constraints is not None
                else parse_constraints(query)
            )
            model_enabled = model_enabled and not constraints.explicit
            intent, correction = await resolve_intent(
                query, constraints, self.catalog, self.infer, self.uow, preview_alias, trace
            )
            hits = await self._retrieve(intent, query, trace)
            trace_scope(intent, hits, self.catalog, trace)
            if commercial_enabled and self.model_search is not None:
                rules = await asyncio.to_thread(self.assemble, intent, hits, self.catalog)
                model_plan = await self.model_search.execute(
                    query, intent, hits, rules, self._retrieve, trace
                )
                planned = model_plan.planned
                if model_plan.model_scopes:
                    intent = replace(intent, scopes=model_plan.model_scopes)
                    trace_scope(intent, hits, self.catalog, trace)
            elif model_enabled and self.tasks is not None and not intent.scopes:
                intent, planned = await rank_online(
                    self.tasks,
                    query,
                    intent,
                    hits,
                    self.catalog,
                    self.assemble,
                    self._retrieve,
                    trace,
                )
            else:
                planned = await asyncio.to_thread(self.assemble, intent, hits, self.catalog)
            trace("ranking", ambiguous=planned.ambiguous, groups=len(planned.groups))
        buyer = BuyerContext(customer, self.catalog)
        search_id = uuid4()
        async with self.uow() as tx:
            if smart:
                needs_license_check = any(
                    self.catalog.families[family.id].product_type == "software"
                    for group in planned.groups
                    for family in (group.candidates or group.families)
                ) or bool(constraints.purchase)
                prepared = None
                if needs_license_check:
                    constraints = constraints.for_software()
                    prepared = await license_groups(
                        self.display,
                        tx.view,
                        planned.groups,
                        constraints,
                        intent.attributes,
                        buyer,
                        intent.family_id,
                        trace,
                        not log,
                        intent.scopes,
                    )
                intent = replace(intent, constraints=constraints, corrected_query=correction)
                groups, blocks = await self.display.fill(
                    tx.view, planned, intent.attributes, intent.family_id, buyer, prepared=prepared
                )
                groups, blocks = shopper_groups(groups, blocks)
            else:
                groups = await self.display.groups(tx.view, planned, intent.attributes)
                blocks = []
            trace(
                "buyer_context",
                customer_id=customer_id,
                segment=buyer.buyer.segment,
                applied=smart,
                offers=buyer.offers,
                order=buyer.order,
            )
            products = {p.family_id: p for g in groups for p in g.products}
            count = sum(p.available and p.role != "requested" for p in products.values())
            trace("assembly", available=count, blocks=len(blocks))
            history = {
                "customer_id": customer_id,
                "segment": customer.segment if customer else "smb",
                "steps": steps,
                "literal": literal,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
                "model_mode": ("cache_only" if self.cache_only else "live")
                if model_enabled or commercial_enabled
                else "rules",
                "model_calls": sum(step.get("model_calls", 0) for step in steps),
                **fill_trace(groups, baseline=not smart),
            }
            if smart and not (model_enabled or commercial_enabled):
                history["model_fallback"] = "model_disabled"
            if model_plan is not None:
                history.update(trace_model_result(model_plan, products.values(), trace))
            result = SearchResult(
                search_id=search_id,
                session_id=session_id,
                query=query,
                engine=engine,
                intent=intent,
                corrected_query=correction,
                absence=scope_absence(
                    intent, count, has_exact=any(p.role == "exact" for p in products.values())
                ),
                ambiguous=planned.ambiguous,
                first_category=planned.first_category,
                category_vendor=planned.category_vendor,
                groups=groups,
                blocks=blocks,
                available_count=count,
                trace=history,
            )
            if log:
                await tx.journal.append(result.record(datetime.now(UTC), synthetic=synthetic))
                await tx.commit()
        return result

    async def _retrieve(self, intent: Intent, query: str, trace: Trace) -> list[Hit]:
        lexical, encoded = await asyncio.gather(
            asyncio.to_thread(self.lexical.search, intent.normalized, 60),
            self.encoder.embed_queries([intent.normalized or query]),
        )
        semantic = self.vectors.search(encoded[0], 60)
        hits = reciprocal_rank(lexical, semantic)
        trace("hybrid_retrieval", lexical=len(lexical), semantic=len(semantic), fused=len(hits))
        return hits

    async def suggest(self, prefix: str, limit: int) -> list[Product]:
        ids = await asyncio.to_thread(self.suggestions.families, prefix, limit)
        if len(prefix.strip()) >= 3:
            intent = await asyncio.to_thread(self.infer, prefix, self.catalog)
            ids = suggestion_ids(prefix, intent, self.catalog, ids)
        async with self.uow() as tx:
            return list((await self.display.products(tx.view, ids[:limit], ())).values())
