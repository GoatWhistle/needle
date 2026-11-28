import json
import re
from collections.abc import Mapping
from enum import StrEnum
from time import perf_counter
from typing import Any

import httpx

from app.domain.errors import ModelFailure
from app.domain.inference import Completion, StructuredRequest, Tier, Usage

ENDPOINT = "chat/completions"
_THINKING = re.compile(r"<think>.*?</think>", re.DOTALL)
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


class JsonMode(StrEnum):
    SCHEMA = "schema"
    OBJECT = "object"
    PROMPT = "prompt"


class _ModeRejected(Exception):
    pass


class OpenAICompatibleModel:
    def __init__(
        self,
        base_url: str,
        models: Mapping[Tier, str],
        api_key: str | None = None,
        timeout_s: float = 8.0,
        json_mode: JsonMode | None = None,
        price_usd_per_mtok: tuple[float, float] | None = None,
        extra_body: Mapping[str, Any] | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        *,
        temperature: float | None = 0.0,
    ) -> None:
        self._models = dict(models)
        self._mode = json_mode
        self._fixed_mode = json_mode is not None
        self._price = price_usd_per_mtok
        self._extra = dict(extra_body or {})
        self._temperature = temperature
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        self._client = httpx.AsyncClient(
            base_url=api_root(base_url), headers=headers, timeout=timeout_s, transport=transport
        )

    @property
    def models(self) -> Mapping[Tier, str]:
        return self._models

    @property
    def json_mode(self) -> JsonMode | None:
        return self._mode

    async def complete(self, request: StructuredRequest) -> Completion:
        model = self._models[request.tier]
        modes = [self._mode] if self._mode else list(JsonMode)
        rejected: list[str] = []
        for mode in modes:
            try:
                completion = await self._call(model, request, mode)
            except _ModeRejected as exc:
                rejected.append(str(exc))
                continue
            self._mode = mode
            return completion
        raise ModelFailure("Language model failed: " + "; ".join(rejected))

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _call(self, model: str, request: StructuredRequest, mode: JsonMode) -> Completion:
        started = perf_counter()
        try:
            response = await self._client.post(ENDPOINT, json=self._body(model, request, mode))
        except httpx.HTTPError as exc:
            raise ModelFailure(f"Language model failed: {type(exc).__name__}") from None
        duration_ms = round((perf_counter() - started) * 1000)
        if not response.is_success:
            detail = f"HTTP {response.status_code}"
            if response.status_code in (400, 422) and not self._fixed_mode:
                raise _ModeRejected(f"{mode.value}: {detail}")
            raise ModelFailure(f"Language model failed: {detail}")
        try:
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelFailure(f"Language model failed: unexpected response {exc!r}") from exc
        output = parse_object(content)
        usage = payload.get("usage") if isinstance(payload, dict) else None
        tokens_in = _count(usage, "prompt_tokens")
        tokens_out = _count(usage, "completion_tokens")
        return Completion(
            output=output,
            usage=Usage(
                model=str(payload.get("model") or model),
                duration_ms=duration_ms,
                input_tokens=tokens_in,
                output_tokens=tokens_out,
                cost_usd=self._cost(tokens_in, tokens_out),
            ),
        )

    def _body(self, model: str, request: StructuredRequest, mode: JsonMode) -> dict[str, Any]:
        system = request.system
        if mode is not JsonMode.SCHEMA:
            system += (
                "\n\nReply with a single JSON object and nothing else. "
                "It must match this JSON Schema:\n" + json.dumps(request.schema, ensure_ascii=False)
            )
        body: dict[str, Any] = {
            **self._extra,
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": request.prompt},
            ],
            "stream": False,
        }
        if self._temperature is not None:
            body["temperature"] = self._temperature
        if mode is JsonMode.SCHEMA:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "task", "schema": request.schema, "strict": False},
            }
        elif mode is JsonMode.OBJECT:
            body["response_format"] = {"type": "json_object"}
        return body

    def _cost(self, tokens_in: int | None, tokens_out: int | None) -> float | None:
        if self._price is None or tokens_in is None or tokens_out is None:
            return None
        return (tokens_in * self._price[0] + tokens_out * self._price[1]) / 1_000_000


def api_root(base_url: str) -> str:
    root = base_url.strip().rstrip("/")
    root = root.removesuffix("/" + ENDPOINT)
    return root + "/"


def parse_object(content: object) -> dict[str, Any]:
    if not isinstance(content, str) or not content.strip():
        raise ModelFailure("Language model failed: empty answer")
    text = _FENCE.sub("", _THINKING.sub("", content).strip()).strip()
    try:
        output = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ModelFailure("Language model failed: answer is not JSON") from None
        try:
            output = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise ModelFailure(f"Language model failed: answer is not JSON ({exc})") from exc
    if not isinstance(output, dict):
        raise ModelFailure("Language model failed: answer is not a JSON object")
    return output


def _count(usage: object, key: str) -> int | None:
    if not isinstance(usage, dict):
        return None
    value = usage.get(key)
    return value if isinstance(value, int) and value >= 0 else None
