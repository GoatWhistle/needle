import asyncio
from collections.abc import Callable
from dataclasses import asdict, replace
from time import perf_counter
from typing import Literal
from uuid import UUID, uuid4

from app.domain.catalog_identity import catalog_key
from app.domain.errors import ProfileNotFound
from app.domain.inference import JsonSchema
from app.domain.license_constraints import LicenseConstraints, parse_constraints
from app.domain.normalization import normalize
from app.domain.retrieval import baseline_results, reciprocal_rank
from app.domain.search import Hit, Intent, PlannedResults, SearchCatalog
from app.domain.search_alias import SearchAlias, alias_intent
from app.usecase.buyer_context import BuyerContext
from app.usecase.category_evidence import scope_absence, trace_scope
from app.usecase.fill_trace import fill_trace
from app.usecase.interface import Embeddings
from app.usecase.interface.index import SuggestionIndex, TextIndex, VectorIndex
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import TaskProviders
from app.usecase.license_selection import license_groups
from app.usecase.merchandising import Merchandising
from app.usecase.named_products import named_products
from app.usecase.online_search import Trace, rank_online
from app.usecase.search_results import SearchResult


class SearchRules:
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
        refinement_deadline_s: float = 8.0,
    ) -> None:
        self.tasks = tasks
        self.cache_only = cache_only
        self.refinement_deadline_s = refinement_deadline_s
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

    async def _rules(
        self,
        query: str,
        session_id: UUID,
        *,
        engine: Literal["smart", "baseline"] = "smart",
        customer_id: int | None = None,
        diagnostic: bool = False,
        legacy_model: bool = False,
        rewrite: Intent | None = None,
        use_model: bool = True,
        literal: bool = False,
        preview_alias: SearchAlias | None = None,
        benchmark_constraints: LicenseConstraints | None = None,
    ) -> SearchResult:
        steps: list[JsonSchema] = []
        started = previous = perf_counter()

        def trace(name: str, **detail: object) -> None:
            nonlocal previous
            now = perf_counter()
            duration_ms = round((now - previous) * 1000, 2)
            steps.append({"name": name, "source": "rules", "duration_ms": duration_ms, **detail})
            previous = now

        customer = None
        if customer_id is not None:
            async with self.uow() as tx:
                customer = await tx.customers.demo_profile(customer_id)
            if customer is None:
                raise ProfileNotFound()
        smart = engine == "smart" and not literal
        model_enabled = use_model and self.tasks is not None and smart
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
            if rewrite is not None:
                intent, constraints = rewrite, rewrite.constraints
                correction = rewrite.corrected_query
                alias_id = None
            else:
                retrieval_query = (
                    constraints.retrieval_query(query) if constraints.explicit else query
                )
                intent = await asyncio.to_thread(self.infer, retrieval_query or query, self.catalog)
                correction = intent.corrected_query
                if correction is not None and constraints.explicit:
                    correction = (
                        None
                        if normalize(retrieval_query) == normalize(correction.text)
                        else (
                            await asyncio.to_thread(self.infer, query, self.catalog)
                        ).corrected_query
                    )
                key = catalog_key(query)
                async with self.uow() as tx:
                    alias_id = await tx.lexicon.accepted_family(key)
                if preview_alias and preview_alias.key == key:
                    alias_id = preview_alias.family_id
                intent = alias_intent(intent, alias_id, self.catalog)
            model_enabled = model_enabled and intent.dictionary_form is None and not intent.platform
            trace(
                "intent",
                normalized=intent.normalized,
                confidence=intent.confidence,
                alias_family=alias_id,
                dictionary_form=intent.dictionary_form,
                corrections=[asdict(edit) for edit in intent.correction_decisions],
            )
            hits = await self._retrieve(intent, query, trace)
            trace_scope(intent, hits, self.catalog, trace)
            if legacy_model and model_enabled and self.tasks is not None and not intent.scopes:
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
            pool = {f.id for group in planned.groups for f in (group.candidates or group.families)}
            trace(
                "ranking",
                ambiguous=planned.ambiguous,
                groups=len(planned.groups),
                all_unavailable=bool(pool)
                and not any(self.catalog.families[f].available_count for f in pool),
            )
        buyer = BuyerContext(customer, self.catalog)
        async with self.uow() as tx:
            if smart:
                needs_license_check = (
                    any(
                        self.catalog.families[family.id].product_type == "software"
                        for group in planned.groups
                        for family in (group.candidates or group.families)
                    )
                    or bool(constraints.purchase)
                    or intent.platform is not None
                )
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
                        diagnostic,
                        intent.scopes,
                        platform=intent.platform,
                    )
                intent = replace(intent, constraints=constraints, corrected_query=correction)
                groups, blocks = await self.display.fill(
                    tx.view,
                    planned,
                    intent.attributes,
                    intent.family_id,
                    buyer,
                    prepared=prepared,
                    intent=intent,
                )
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
            count = sum(p.available for p in products.values())
            if smart and not count:
                named = await named_products(
                    self.display, tx.view, query, intent.attributes, buyer
                )
                if named is not None:
                    groups = [*groups, named]
                    products.update({p.family_id: p for p in named.products})
                    count = sum(p.available for p in products.values())
                    trace("named_products", families=[p.family_id for p in named.products])
            trace("assembly", available=count, blocks=len(blocks))
            history = {
                "customer_id": customer_id,
                "segment": customer.segment if customer else "smb",
                "steps": steps,
                "literal": literal,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
                "model_mode": ("cache_only" if self.cache_only else "live")
                if model_enabled
                else "rules",
                "model_calls": sum(step.get("model_calls", 0) for step in steps),
                **fill_trace(groups, baseline=not smart),
            }
            return SearchResult(
                search_id=uuid4(),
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

    async def _retrieve(self, intent: Intent, query: str, trace: Trace) -> list[Hit]:
        lexical, encoded = await asyncio.gather(
            asyncio.to_thread(self.lexical.search, intent.normalized, 60),
            self.encoder.embed_queries([intent.normalized or query]),
        )
        semantic = self.vectors.search(encoded[0], 60)
        hits = reciprocal_rank(lexical, semantic)
        trace(
            "hybrid_retrieval",
            lexical=len(lexical),
            semantic=len(semantic),
            fused=len(hits),
            lexical_ids=[h.id for h in lexical if h.kind == "family"],
            semantic_ids=[h.id for h in semantic if h.kind == "family"],
            fused_ids=[h.id for h in hits if h.kind == "family"],
        )
        return hits
