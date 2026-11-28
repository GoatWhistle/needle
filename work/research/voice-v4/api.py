from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter
from typing import cast

import httpx
from scoring import SearchResult, first_family


@dataclass(frozen=True)
class Response:
    status: int | None
    code: str | None
    client_ms: float
    data: dict[str, object]


def request(call: Callable[[], httpx.Response]) -> Response:
    started = perf_counter()
    try:
        reply = call()
    except httpx.RequestError as error:
        return Response(
            None, type(error).__name__, (perf_counter() - started) * 1000, {}
        )
    try:
        data = reply.json()
    except ValueError:
        data = None
    duration = (perf_counter() - started) * 1000
    if not isinstance(data, dict):
        return Response(reply.status_code, "invalid_json_response", duration, {})
    reported_code = data.get("code")
    code = reported_code if isinstance(reported_code, str) else None
    if reply.status_code != 200 and code is None:
        code = "missing_error_code"
    return Response(reply.status_code, code, duration, cast(dict[str, object], data))


def transcribe(
    client: httpx.Client, clip: Path, content_type: str = "audio/webm"
) -> Response:
    with clip.open("rb") as audio:
        response = request(
            lambda: client.post(
                "/api/v1/speech/transcriptions",
                files={"audio": (clip.name, audio, content_type)},
            )
        )
    if response.status != 200 or response.code:
        return response
    if not all(
        isinstance(response.data.get(field), str)
        for field in ("text", "raw_text", "model")
    ):
        return Response(
            response.status, "invalid_transcription", response.client_ms, response.data
        )
    return response


def search(client: httpx.Client, query: str) -> SearchResult:
    response = request(
        lambda: client.post(
            "/api/v1/evaluation/search",
            json={
                "query": query,
                "engine": "smart",
                "use_model": False,
                "literal": False,
            },
        )
    )
    if response.status != 200 or response.code:
        return SearchResult(response.status, code=response.code)
    result = response.data
    if result.get("query") != query or result.get("engine") != "smart":
        return SearchResult(response.status, code="response_identity_mismatch")
    trace = result.get("trace")
    if not isinstance(trace, dict):
        return SearchResult(response.status, code="missing_trace")
    if trace.get("model_mode") != "rules" or trace.get("model_calls") != 0:
        raise RuntimeError("Evaluation search did not confirm model-free execution")
    try:
        return SearchResult(200, first_family(result))
    except TypeError:
        return SearchResult(response.status, code="invalid_search_result")
