from app.adapter.task_facts import (
    INTEGER,
    STRING,
    array,
    covered,
    facts,
    fields,
    grounded,
    request,
    sources,
)
from app.domain.inference import JsonSchema, Tier
from app.domain.search import SearchFamily
from app.usecase.interface.tasks import FamilyFacts, TaskAnswer
from app.usecase.task_execution import TaskExecutor


class LlmFamilyEnricher:
    def __init__(self, executor: TaskExecutor) -> None:
        self.executor = executor

    async def enrich(
        self, families: tuple[SearchFamily, ...]
    ) -> TaskAnswer[tuple[FamilyFacts, ...]]:
        schema = fields(
            families=array(
                fields(
                    family_id=INTEGER,
                    purpose=STRING,
                    attributes=array(STRING),
                    synonyms=array(STRING),
                )
            )
        )
        indexed = {f.id: f for f in families}

        def decode(out: JsonSchema) -> tuple[FamilyFacts, ...]:
            rows = out["families"]
            covered(rows, families)
            result = []
            for row in rows:
                f = indexed[row["family_id"]]
                purpose, attributes, synonyms = row["purpose"], row["attributes"], row["synonyms"]
                if purpose and not grounded(purpose, sources(f)):
                    raise ValueError("Unsupported family purpose")
                if any(not grounded(a, sources(f)) for a in attributes):
                    raise ValueError("Unsupported family attributes")
                if any(not grounded(s, (f.name, f.description[:700])) for s in synonyms):
                    raise ValueError("Unsupported family synonyms")
                result.append(FamilyFacts(f.id, purpose, tuple(attributes), tuple(synonyms)))
            return tuple(result)

        return await self.executor.execute(
            "enrichment.v1",
            *request(
                "Extract one entry per family. Copy a purpose phrase and attributes verbatim. "
                "Use synonyms only for product aliases actually named in the name or description. "
                "Leave unsupported fields empty.",
                schema,
                {"families": [facts(f) for f in families]},
                decode,
                Tier.SMART,
            ),
        )
