from dataclasses import replace
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from app.domain.license_constraints import LicenseConstraints
from app.domain.search import Intent
from app.domain.search_alias import SearchAlias
from app.usecase.search_repair import SearchRepair
from app.usecase.search_results import SearchResult
from app.usecase.search_rules import SearchRules


class Search(SearchRules):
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
            legacy_model=delivery == "initial",
        )
        result = initial
        if delivery == "final":
            repair = SearchRepair(self.catalog, self.tasks.rewriter if self.tasks else None)
            result = repair.prepare(initial, enabled=use_model)

            async def rerun(intent: Intent) -> SearchResult:
                return await self._rules(
                    query, session_id, customer_id=customer_id, diagnostic=not log, rewrite=intent
                )

            if result.refinement_state == "eligible":
                result = await repair.run(result, rerun, deadline_s=self.refinement_deadline_s)
            else:
                result = replace(result, trace={**result.trace, "refinement_ms": 0.0})
        if log:
            async with self.uow() as tx:
                await tx.journal.append(result.record(datetime.now(UTC), synthetic=synthetic))
                await tx.commit()
        return result
