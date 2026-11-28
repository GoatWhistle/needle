import asyncio
import hashlib
import json
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict, dataclass

from app.domain.errors import ModelFailure
from app.domain.inference import JsonSchema, StructuredRequest, Tier, Usage
from app.usecase.dto import ModelAnswer
from app.usecase.interface.model import LanguageModel
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.tasks import TaskAnswer


@dataclass(slots=True)
class TaskAttempt:
    model: str | None = None
    calls: int = 0
    usage: Usage | None = None


_attempt: ContextVar[TaskAttempt | None] = ContextVar("task_attempt", default=None)


@contextmanager
def track_attempt() -> Iterator[TaskAttempt]:
    attempt = TaskAttempt()
    token = _attempt.set(attempt)
    try:
        yield attempt
    finally:
        _attempt.reset(token)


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
        attempt = _attempt.get()
        if attempt is not None:
            attempt.model = model
        payload = json.dumps(asdict(request), sort_keys=True, separators=(",", ":"))
        if self.cache_namespace:
            payload = self.cache_namespace + "\0" + payload
        key = hashlib.sha256(payload.encode()).hexdigest()
        async with self.uow() as tx:
            cached = await tx.cache.get(task, key, model)
        if cached is not None:
            try:
                output = dict(cached.output)
                actual = output.pop("_provider_model", model)
                value = decode(output)
            except (KeyError, TypeError, ValueError) as exc:
                raise TaskFailure("Cached task output failed validation", 0, model) from exc
            else:
                return TaskAnswer(value, Usage(actual, input_tokens=0, output_tokens=0), True)
        if self.cache_only:
            raise CacheMiss(model)
        try:
            async with asyncio.timeout(self.timeout_s):
                if attempt is not None:
                    attempt.calls += 1
                answer = await self.language.complete(request)
                if attempt is not None:
                    attempt.usage = answer.usage
        except TimeoutError as exc:
            raise TaskTimeout("Language model timed out", 1, model) from exc
        except ModelFailure as exc:
            raise TaskFailure(str(exc), 1, model) from exc
        try:
            value = decode(answer.output)
        except (KeyError, TypeError, ValueError) as exc:
            raise TaskFailure("Invalid language model task output", 1, model, answer.usage) from exc
        usage = answer.usage
        async with self.uow() as tx:
            await tx.cache.save(
                ModelAnswer(
                    task=task,
                    input_key=key,
                    model=model,
                    output={**answer.output, "_provider_model": usage.model},
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                )
            )
            await tx.commit()
        return TaskAnswer(value, usage, False)
