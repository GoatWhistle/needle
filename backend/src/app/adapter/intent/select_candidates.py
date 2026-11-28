from dataclasses import asdict, replace

from app.adapter.task_facts import BOOLEAN, INTEGER, STRING, array, fields, request
from app.domain.inference import Effort, JsonSchema
from app.domain.model_selection import CandidateCard, ModelPick, ModelSelection
from app.domain.query_reading import QueryReading
from app.usecase.interface.tasks import TaskAnswer
from app.usecase.task_execution import TaskExecutor

SCHEMA = fields(abstain=BOOLEAN, picks=array(fields(id=INTEGER, reason=STRING)))


class LlmCandidateSelector:
    def __init__(self, executor: TaskExecutor, instruction: str) -> None:
        self.executor = executor
        self.instruction = instruction

    async def select(
        self, query: str, reading: QueryReading | None, cards: tuple[CandidateCard, ...]
    ) -> TaskAnswer[ModelSelection]:
        def decode(output: JsonSchema) -> ModelSelection:
            picks = output["picks"]
            if len(picks) > 8 or any(len(pick["reason"]) > 240 for pick in picks):
                raise ValueError("Selection exceeds output limits")
            return ModelSelection(
                tuple(ModelPick(pick["id"], pick["reason"]) for pick in picks), output["abstain"]
            )

        structured, checked = request(
            self.instruction,
            SCHEMA,
            {
                "query": query,
                "reading": asdict(reading) if reading else None,
                "candidates": [asdict(card) for card in cards],
            },
            decode,
        )
        return await self.executor.execute(
            "judge", replace(structured, effort=Effort.LOW), checked
        )
