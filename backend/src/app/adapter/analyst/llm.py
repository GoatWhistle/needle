from app.adapter.task_facts import facts, fields, grounded, nullable, request
from app.domain.inference import JsonSchema, Tier
from app.domain.search import SearchFamily
from app.usecase.interface.tasks import Diagnosis, TaskAnswer
from app.usecase.task_execution import TaskExecutor


class LlmFailureAnalyst:
    def __init__(self, executor: TaskExecutor) -> None:
        self.executor = executor

    async def analyze(
        self,
        queries: tuple[str, ...],
        candidates: tuple[SearchFamily, ...],
    ) -> TaskAnswer[Diagnosis]:
        schema = fields(
            cause={
                "type": "string",
                "enum": ["catalog_gap", "not_found", "unavailable", "ambiguous"],
            },
            synonym=nullable("string"),
            family_id=nullable("integer"),
        )
        indexed = {f.id: f for f in candidates}

        def decode(out: JsonSchema) -> Diagnosis:
            cause, synonym, target = out["cause"], out["synonym"], out["family_id"]
            if target is not None and target not in indexed:
                raise ValueError("Unknown family")
            if synonym is not None and (
                cause != "not_found" or target is None or not grounded(synonym, queries)
            ):
                raise ValueError("Unsubstantiated synonym")
            if cause == "unavailable" and (target is None or indexed[target].available_count != 0):
                raise ValueError("Missing evidence of unavailability")
            if cause == "catalog_gap" and target is not None:
                raise ValueError("Catalog gap cannot target a family")
            return Diagnosis(cause, synonym, target)

        return await self.executor.execute(
            "analyst.v1",
            *request(
                "Diagnose the failed queries. For a missed existing family (not_found) propose "
                "a verbatim query phrase as synonym only when its meaning matches that family. "
                "For unavailable identify an unavailable family. For catalog_gap return no family. "
                "For ambiguous queries do not propose a synonym.",
                schema,
                {"queries": queries, "candidates": [facts(f) for f in candidates]},
                decode,
                Tier.SMART,
            ),
        )
