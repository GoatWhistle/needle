from dataclasses import asdict

from app.adapter.task_facts import STRING, facts, fields, nullable, request
from app.domain.inference import JsonSchema
from app.domain.search import Intent, SearchFamily
from app.usecase.interface.tasks import Rewrite, TaskAnswer
from app.usecase.task_execution import TaskExecutor


class LlmQueryRewriter:
    def __init__(self, executor: TaskExecutor) -> None:
        self.executor = executor

    async def rewrite(
        self,
        raw_query: str,
        preserved_constraints: Intent,
        scopes: tuple[str, ...],
        candidates: tuple[SearchFamily, ...],
    ) -> TaskAnswer[Rewrite | None]:
        schema = fields(
            text=nullable("string"),
            scope_id=nullable("string"),
            family_id=nullable("integer"),
            reason=STRING,
        )

        def decode(out: JsonSchema) -> Rewrite | None:
            if out["text"] is None:
                return None
            return Rewrite(out["text"], out["scope_id"], out["family_id"], out["reason"][:256])

        return await self.executor.execute(
            "query_rewrite",
            *request(
                "Propose one retrieval query using only these reviewed scopes or candidate family IDs. "
                "Preserve the requested product, numbers, named vendor, negations, role, origin and "
                "purchase constraints. Never infer compatibility. Return null text to abstain.",
                schema,
                {
                    "query": raw_query,
                    "intent": asdict(preserved_constraints),
                    "scope_ids": scopes,
                    "families": [facts(f) for f in candidates],
                },
                decode,
            ),
        )
