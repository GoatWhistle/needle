import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from time import perf_counter
from typing import Literal
from uuid import UUID

from app.domain.license_constraints import LicenseConstraints
from app.domain.search import Intent
from app.domain.search_alias import SearchAlias
from app.usecase.category_evidence import suggestion_ids
from app.usecase.dto import Customer
from app.usecase.offer_review import review_offers
from app.usecase.search_repair import SearchRepair
from app.usecase.search_results import Product, SearchResult
from app.usecase.search_rules import SearchRules


class Search(SearchRules):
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
        delivery: Literal["initial", "final"] = "final",
    ) -> SearchResult:
        if preview_alias is not None and log:
            raise ValueError("A synonym preview must be evaluated without journal writes")
        started = perf_counter()
        review = (
            engine == "smart"
            and use_model
            and not literal
            and delivery == "final"
            and not synthetic
        )
        initial = await self._rules(
            query,
            session_id,
            engine=engine,
            customer_id=customer_id,
            diagnostic=not log,
            use_model=use_model,
            literal=literal,
            preview_alias=preview_alias,
            benchmark_constraints=benchmark_constraints,
            collect_pool=review,
            legacy_model=delivery == "initial",
        )
        result = initial
        if delivery == "final":
            repair = SearchRepair(self.catalog, self.tasks.rewriter if self.tasks else None)
            result = repair.prepare(
                initial,
                enabled=use_model
                and initial.intent.dictionary_form is None
                and initial.intent.platform is None,
            )

            async def rerun(intent: Intent) -> SearchResult:
                return await self._rules(
                    query,
                    session_id,
                    customer_id=customer_id,
                    diagnostic=not log,
                    rewrite=intent,
                    collect_pool=review,
                )

            if result.refinement_state == "eligible":
                result = await repair.run(result, rerun, deadline_s=self.refinement_deadline_s)
            else:
                result = replace(result, trace={**result.trace, "refinement_ms": 0.0})
        if review:
            result = await review_offers(
                result,
                self.tasks.reviewer if self.tasks else None,
                self.display,
                self.uow,
                customer_id,
                self.cache_only,
            )
            result = replace(
                result,
                review_pool=(),
                trace={
                    **result.trace,
                    "duration_ms": round((perf_counter() - started) * 1000, 2),
                },
            )
        if log:
            async with self.uow() as tx:
                await tx.journal.append(result.record(datetime.now(UTC), synthetic=synthetic))
                await tx.commit()
        return result

    async def suggest(self, prefix: str, limit: int) -> list[Product]:
        ids = await asyncio.to_thread(self.suggestions.families, prefix, limit)
        if len(prefix.strip()) >= 3:
            intent = await asyncio.to_thread(self.infer, prefix, self.catalog)
            ids = suggestion_ids(prefix, intent, self.catalog, ids)
        async with self.uow() as tx:
            return list((await self.display.products(tx.view, ids[:limit], ())).values())
