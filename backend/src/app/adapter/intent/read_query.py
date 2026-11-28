from dataclasses import asdict, replace

from app.adapter.task_facts import BOOLEAN, STRING, array, fields, nullable, request
from app.domain.inference import Effort, JsonSchema
from app.domain.query_reading import CatalogMap, QueryReading
from app.usecase.interface.tasks import TaskAnswer
from app.usecase.task_execution import TaskExecutor

SCHEMA = fields(
    task=nullable("string"),
    vendor=nullable("string"),
    product=nullable("string"),
    rewrite=STRING,
    constraints=array(STRING),
    abstain=BOOLEAN,
)


class LlmQueryReader:
    def __init__(self, executor: TaskExecutor, instruction: str) -> None:
        self.executor = executor
        self.instruction = instruction

    async def read(self, query: str, catalog: CatalogMap) -> TaskAnswer[QueryReading]:
        def decode(output: JsonSchema) -> QueryReading:
            reading = QueryReading(
                task=output["task"],
                vendor=output["vendor"],
                product=output["product"],
                rewrite=output["rewrite"].strip(),
                constraints=tuple(output["constraints"]),
                abstain=output["abstain"],
            )
            reading.validate(catalog)
            return reading

        structured, checked = request(
            self.instruction, SCHEMA, {"query": query, "catalog": asdict(catalog)}, decode
        )
        return await self.executor.execute(
            "intent", replace(structured, effort=Effort.MEDIUM), checked
        )
