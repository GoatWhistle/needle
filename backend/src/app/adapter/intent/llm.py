from dataclasses import asdict

from app.adapter.task_facts import (
    STRING,
    array,
    facts,
    fields,
    grounded,
    nullable,
    request,
    sources,
)
from app.domain.inference import JsonSchema
from app.domain.search import Intent, SearchFamily
from app.usecase.interface.tasks import TaskAnswer
from app.usecase.task_execution import TaskExecutor


class LlmIntentParser:
    def __init__(self, executor: TaskExecutor) -> None:
        self.executor = executor

    async def parse(
        self,
        query: str,
        previous: Intent,
        candidates: tuple[SearchFamily, ...],
    ) -> TaskAnswer[Intent]:
        schema = fields(
            vendor=nullable("string"),
            family_id=nullable("integer"),
            category_id=nullable("integer"),
            attributes=array(STRING),
            confidence={"type": "number"},
        )

        def decode(out: JsonSchema) -> Intent:
            matches = [
                f
                for f in candidates
                if (out["family_id"] is None or f.id == out["family_id"])
                and (out["vendor"] is None or f.vendor == out["vendor"])
                and (out["category_id"] is None or f.category_id == out["category_id"])
            ]
            if not matches and any(
                out[k] is not None for k in ("family_id", "vendor", "category_id")
            ):
                raise ValueError("Inconsistent catalog references")
            attrs = tuple(out["attributes"])
            if attrs and not any(all(grounded(a, sources(f)) for a in attrs) for f in matches):
                raise ValueError("Unsupported attributes")
            if not 0 <= out["confidence"] <= 1:
                raise ValueError("Invalid confidence")
            return Intent(
                normalized=previous.normalized,
                vendor=out["vendor"],
                category_id=out["category_id"],
                family_id=out["family_id"],
                attributes=attrs,
                confidence=float(out["confidence"]),
            )

        prior = asdict(previous)
        prior.pop("corrected_query")
        return await self.executor.execute(
            "intent",
            *request(
                "Infer the buyer's intent. Use matching candidate IDs and vendor key, null when "
                "uncertain. Copy requested attributes verbatim from one matching candidate. "
                "Estimate confidence from 0 to 1.",
                schema,
                {
                    "query": query,
                    "previous": prior,
                    "candidates": [facts(f) for f in candidates],
                },
                decode,
            ),
        )
