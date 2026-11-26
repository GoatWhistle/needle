import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from time import perf_counter
from typing import Literal
from uuid import UUID, uuid4

from app.domain.assembly import assemble as assemble_judged
from app.domain.catalog_identity import catalog_key
from app.domain.errors import ProfileNotFound
from app.domain.inference import JsonSchema
from app.domain.retrieval import baseline_results, reciprocal_rank
from app.domain.search import Hit, Intent, PlannedResults, SearchCatalog
from app.domain.search_alias import SearchAlias, alias_intent
from app.usecase.buyer_context import BuyerContext
from app.usecase.dto import Customer
from app.usecase.fill_trace import fill_trace
from app.usecase.interface import Embeddings
from app.usecase.interface.index import SuggestionIndex, TextIndex, VectorIndex
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import TaskProviders
from app.usecase.merchandising import Merchandising
from app.usecase.online_search import Trace, judge, refine, shortlist
from app.usecase.search_results import Product, SearchResult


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
    ) -> None:
        self.tasks = tasks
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
        preview_alias: SearchAlias | None = None,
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
        model_enabled = use_model and self.tasks is not None and engine == "smart"
        if engine == "baseline":
            intent = Intent(normalized=query)
            hits = await asyncio.to_thread(self.baseline.search, query, 24)
            planned = baseline_results(hits, self.catalog)
            trace("baseline_bm25", candidates=len(hits))
        else:
            intent = await asyncio.to_thread(self.infer, query, self.catalog)
            key = catalog_key(query)
            async with self.uow() as tx:
                alias_id = await tx.lexicon.accepted_family(key)
            if preview_alias and preview_alias.key == key:
                alias_id = preview_alias.family_id
            intent = alias_intent(intent, alias_id, self.catalog)
            trace(
                "intent",
                normalized=intent.normalized,
                confidence=intent.confidence,
                alias_family=alias_id,
            )
            hits = await self._retrieve(intent, query, trace)
            if model_enabled:
                intent, planned = await self._rank(query, intent, hits, trace)
            else:
                planned = await asyncio.to_thread(self.assemble, intent, hits, self.catalog)
            trace("ranking", ambiguous=planned.ambiguous, groups=len(planned.groups))
        buyer = BuyerContext(customer, self.catalog)
        search_id = uuid4()
        async with self.uow() as tx:
            if engine == "smart":
                groups, blocks = await self.display.fill(
                    tx.view, planned, intent.attributes, intent.family_id, buyer
                )
            else:
                groups = await self.display.groups(tx.view, planned, intent.attributes)
                blocks = []
            trace(
                "buyer_context",
                customer_id=customer_id,
                segment=buyer.buyer.segment,
                applied=engine == "smart",
                offers=buyer.offers,
                order=buyer.order,
            )
            products = {p.family_id: p for g in groups for p in g.products}
            count = sum(p.available for p in products.values())
            trace("assembly", available=count, blocks=len(blocks))
            history = {
                "customer_id": customer_id,
                "segment": customer.segment if customer else "smb",
                "steps": steps,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
                "model_mode": ("cache_only" if self.cache_only else "live")
                if model_enabled
                else "rules",
                "model_calls": sum(step.get("model_calls", 0) for step in steps),
                **fill_trace(groups, baseline=engine == "baseline"),
            }
            result = SearchResult(
                search_id=search_id,
                session_id=session_id,
                query=query,
                engine=engine,
                intent=intent,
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

    async def _rank(
        self, query: str, intent: Intent, hits: list[Hit], trace: Trace
    ) -> tuple[Intent, PlannedResults]:
        if self.tasks is None or intent.confidence >= 0.85 or not 0 < len(query) <= 256:
            return intent, await asyncio.to_thread(self.assemble, intent, hits, self.catalog)
        cards = shortlist(hits, self.catalog)
        if not cards:
            return intent, await asyncio.to_thread(self.assemble, intent, hits, self.catalog)
        if len(intent.normalized.split()) == 1:
            plan = await asyncio.to_thread(self.assemble, intent, hits, self.catalog)
            if plan.ambiguous:
                return intent, plan
        refined = await refine(self.tasks, query, intent, cards, trace)
        if refined.normalized != intent.normalized:
            hits = await self._retrieve(refined, query, trace)
            cards = shortlist(hits, self.catalog)
        if refined.family_id is None:
            verdicts = await judge(self.tasks, query, refined, cards, trace)
            if verdicts:
                return refined, await asyncio.to_thread(
                    assemble_judged, refined, hits, self.catalog, verdicts
                )
        return refined, await asyncio.to_thread(self.assemble, refined, hits, self.catalog)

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
        ids = await asyncio.to_thread(self.suggestions.families, prefix, limit * 3)
        if len(prefix.strip()) >= 3:
            intent = await asyncio.to_thread(self.infer, prefix, self.catalog)
            corrected = await asyncio.to_thread(
                self.suggestions.families, intent.normalized, limit * 3
            )
            ids = list(dict.fromkeys([*ids, *corrected]))
            ids.sort(
                key=lambda i: (
                    i != intent.family_id,
                    bool(intent.vendor and self.catalog.families[i].vendor != intent.vendor),
                    not self.catalog.families[i]
                    .name.casefold()
                    .startswith(intent.normalized.casefold()),
                )
            )
        async with self.uow() as tx:
            return list((await self.display.products(tx.view, ids[:limit], ())).values())
