import asyncio
import hashlib
import json
from collections.abc import Callable, Mapping
from dataclasses import asdict

from app.domain.errors import ModelFailure
from app.domain.inference import JsonSchema, StructuredRequest, Tier, Usage
from app.usecase.dto import ModelAnswer
from app.usecase.interface.model import LanguageModel
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import TaskAnswer


class TaskFailure(ModelFailure):
    def __init__(
        self, message: str, model_calls: int, model: str, usage: Usage | None = None
    ) -> None:
        super().__init__(message)
        self.model = model
        self.model_calls = model_calls
        self.usage = usage


class TaskTimeout(TaskFailure):
    pass


class InvalidTaskOutput(TaskFailure):
    pass


class CacheMiss(TaskFailure):
    def __init__(self, model: str) -> None:
        super().__init__("No cached language model result", 0, model)


class TaskExecutor:
    def __init__(
        self,
        language: LanguageModel,
        uow: UnitOfWorkFactory,
        models: Mapping[Tier, str],
        timeout_s: float,
        cache_only: bool = False,
        cache_namespace: str = "",
    ) -> None:
        self.language = language
        self.uow = uow
        self.models = dict(models)
        self.timeout_s = timeout_s
        self.cache_only = cache_only
        self.cache_namespace = cache_namespace

    async def execute[T](
        self,
        task: str,
        request: StructuredRequest,
        decode: Callable[[JsonSchema], T],
    ) -> TaskAnswer[T]:
        model = self.models[request.tier]
        payload = json.dumps(asdict(request), sort_keys=True, separators=(",", ":"))
        if self.cache_namespace:
            payload = self.cache_namespace + "\0" + payload
        key = hashlib.sha256(payload.encode()).hexdigest()
        async with self.uow() as tx:
            cached = await tx.cache.get(task, key, model)
        if cached is not None:
            try:
                value = decode(cached.output)
            except (KeyError, TypeError, ValueError) as exc:
                raise InvalidTaskOutput("Cached task output failed validation", 0, model) from exc
            else:
                return TaskAnswer(value, Usage(model, input_tokens=0, output_tokens=0), True)
        if self.cache_only:
            raise CacheMiss(model)
        try:
            async with asyncio.timeout(self.timeout_s):
                answer = await self.language.complete(request)
        except TimeoutError as exc:
            raise TaskTimeout("Language model timed out", 1, model) from exc
        except ModelFailure as exc:
            raise TaskFailure(str(exc), 1, model) from exc
        try:
            value = decode(answer.output)
        except (KeyError, TypeError, ValueError) as exc:
            raise InvalidTaskOutput(
                "Invalid language model task output", 1, model, answer.usage
            ) from exc
        usage = answer.usage
        async with self.uow() as tx:
            await tx.cache.save(
                ModelAnswer(
                    task=task,
                    input_key=key,
                    model=usage.model,
                    output=answer.output,
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                )
            )
            await tx.commit()
        return TaskAnswer(value, usage, False)
