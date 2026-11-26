from app.adapter.task_facts import INTEGER, array, covered, facts, fields, request
from app.domain.inference import JsonSchema
from app.domain.search import SearchFamily
from app.usecase.interface.tasks import TaskAnswer, Verdict
from app.usecase.task_execution import TaskExecutor


class LlmCandidateJudge:
    def __init__(self, executor: TaskExecutor) -> None:
        self.executor = executor

    async def judge(
        self,
        query: str,
        candidates: tuple[SearchFamily, ...],
    ) -> TaskAnswer[tuple[Verdict, ...]]:
        schema = fields(
            verdicts=array(
                fields(
                    family_id=INTEGER,
                    verdict={"type": "string", "enum": ["exact", "substitute", "irrelevant"]},
                )
            )
        )

        def decode(out: JsonSchema) -> tuple[Verdict, ...]:
            rows = out["verdicts"]
            covered(rows, candidates)
            return tuple(Verdict(r["family_id"], r["verdict"]) for r in rows)

        return await self.executor.execute(
            "judge.v1",
            *request(
                "Classify every candidate once: exact matches the requested product, substitute "
                "serves the same need, irrelevant otherwise.",
                schema,
                {"query": query, "candidates": [facts(f) for f in candidates]},
                decode,
            ),
        )
