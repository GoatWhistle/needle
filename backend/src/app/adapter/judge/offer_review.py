from app.adapter.task_facts import INTEGER, array, fields, request
from app.domain.inference import JsonSchema
from app.usecase.interface.tasks import TaskAnswer
from app.usecase.task_execution import TaskExecutor


class LlmOfferReviewer:
    def __init__(self, executor: TaskExecutor) -> None:
        self.executor = executor

    async def select(self, payload: JsonSchema) -> TaskAnswer[list[list[int]]]:
        groups = payload["groups"]

        def decode(out: JsonSchema) -> list[list[int]]:
            selections = out["groups"]
            if len(selections) != len(groups):
                raise ValueError("Missing result group")
            for ids, group in zip(selections, groups, strict=True):
                allowed = {item["id"] for item in group["offers"]}
                if len(ids) > 4 or len(set(ids)) != len(ids) or not allowed.issuperset(ids):
                    raise ValueError("Invalid selection for result group")
            return selections

        return await self.executor.execute(
            "judge",
            *request(
                "Review the initial catalogue results against the original Russian buyer query. "
                "Return an ordered list of at most four family IDs per input group, in group order. "
                "Keep relevant initial offers; remove irrelevant ones or use a better supplied reserve. "
                "Prefer the exact named product and edition. Preserve vendor, purchase, capacity, "
                "platform and negation constraints. For a replacement request select suitable analogues. "
                "Use the profile as a preference after relevance. A vague preference for speed is not "
                "proof of benchmark performance. Keep relevant antivirus products for such a request. "
                "If no offer meets the need return an empty list for that group.",
                fields(groups=array(array(INTEGER))),
                payload,
                decode,
            ),
        )
