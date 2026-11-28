import asyncio
from typing import ClassVar
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.adapter.log.stdlib import StdlibLogger
from app.controller.errors import ErrorHandlers
from app.controller.search.router import router
from app.domain.assembly import assemble
from app.domain.category_scope import Capability, CategoryScope
from app.domain.errors import ModelFailure
from app.domain.inference import Completion, StructuredRequest, Tier, Usage
from app.domain.search import Hit, Intent, SearchCatalog, SearchFamily
from app.repository.memory.uow import MemoryStore
from app.task_runtime import build_tasks
from app.usecase.activity import SearchActivity
from app.usecase.dto import Position
from app.usecase.search import Search


class Model:
    models: ClassVar[dict[Tier, str]] = dict.fromkeys(Tier, "test-model")

    def __init__(self, outcome: str) -> None:
        self.calls = 0
        self.outcome = outcome

    async def complete(self, request: StructuredRequest) -> Completion:
        self.calls += 1
        if self.outcome == "timeout":
            await asyncio.sleep(10)
        if self.outcome == "provider_failure":
            raise ModelFailure()
        return Completion(
            {
                "text": "Document Studio",
                "scope_id": "documents" if self.outcome == "accepted" else "foreign",
                "family_id": 1,
                "reason": "Catalog title",
            },
            Usage("actual-test-model", input_tokens=11, output_tokens=7),
        )


def configured_app(model: Model) -> FastAPI:
    catalog = SearchCatalog(
        {
            1: SearchFamily(
                id=1,
                name="Document Studio",
                vendor="acme",
                vendor_name="Acme",
                category_id=2,
                category="Documents",
                product_type="software",
                description="",
                variant_count=1,
                available_count=1,
                popularity=0,
                margin=0,
            )
        },
        {},
        scopes=(
            CategoryScope(
                "documents", ("documents",), (), False, (Capability(1, "main", "feed", "fact"),)
            ),
        ),
    )
    storage = MemoryStore()
    storage.state.catalog.positions[1] = Position(
        id=1,
        family_id=1,
        name="Document Studio",
        description="",
        url="feed",
        price=100,
        old_price=0,
        available=True,
        picture_url=None,
        attributes={"Тип лицензии": ["Полная версия"]},
    )
    index = Mock()
    index.search.return_value = [Hit(id=1, kind="family", score=0.1)]
    encoder = AsyncMock()
    encoder.embed_queries.return_value = [[1.0]]
    engine = Search(
        catalog,
        index,
        index,
        index,
        Mock(),
        encoder,
        storage.transaction,
        lambda query, _: Intent(normalized=query),
        assemble,
        tasks=build_tasks(model, storage.transaction, 8),
        refinement_deadline_s=0.1 if model.outcome == "timeout" else 8,
    )
    app = FastAPI()
    ErrorHandlers(StdlibLogger("test")).register(app)
    app.include_router(router, prefix="/api/v1")
    app.state.search = engine
    app.state.activity = SearchActivity(storage.transaction)
    return app


@pytest.mark.parametrize(
    ("query", "enabled", "outcome", "calls", "decision", "reason", "expected"),
    [
        ("mystery", False, "accepted", 0, "skip", "disabled", 0),
        ("document studio", True, "accepted", 0, "skip", "supported_lead", 1),
        ("mystery", True, "accepted", 1, "admit", "strict_improvement", 1),
        ("mystery", True, "rejected", 1, "admit", "ungrounded", 0),
        ("mystery", True, "provider_failure", 1, "admit", "provider_failure", 0),
        ("mystery", True, "timeout", 1, "admit", "timeout", 0),
    ],
)
def test_evaluation_returns_final_repair_without_journalling(
    query: str,
    enabled: bool,
    outcome: str,
    calls: int,
    decision: str,
    reason: str,
    expected: int,
) -> None:
    model = Model(outcome)
    with TestClient(configured_app(model)) as client:
        response = client.post(
            "/api/v1/evaluation/search",
            json={"query": query, "use_model": enabled, "delivery": "final"},
        )
        assert response.status_code == 200
        result = response.json()
        trace = result["trace"]
        assert trace["model_calls"] == model.calls == calls
        detect, rewrite, _, _, verdict = trace["repair_steps"]
        assert detect["status"] == decision
        assert reason in (detect["reason"] if decision == "skip" else verdict["reason"])
        assert result["revision"] == (2 if reason == "strict_improvement" else 1)
        assert result["available_count"] == expected
        if reason == "strict_improvement":
            assert result["groups"][0]["products"][0]["position_id"] == 1
            assert rewrite["model"] == "actual-test-model"
            assert (rewrite["input_tokens"], rewrite["output_tokens"]) == (11, 7)
        if reason == "timeout":
            assert rewrite["input_tokens"] is None and rewrite["output_tokens"] is None
        assert client.get(f"/api/v1/search/{result['search_id']}/trace").status_code == 404
        assert client.get("/api/v1/metrics").json()["searches"] == 0


def test_search_journals_only_the_accepted_result() -> None:
    model = Model("accepted")
    with TestClient(configured_app(model)) as client:
        response = client.post("/api/v1/search", json={"query": "mystery"})
        assert response.status_code == 200
        result = response.json()
        assert result["refinement_state"] == "accepted"
        path = f"/api/v1/search/{result['search_id']}"
        assert client.get(f"{path}/trace").json() == result["trace"]
        assert client.get("/api/v1/metrics").json()["searches"] == model.calls == 1
        assert (
            client.post(f"{path}/interaction", json={"family_id": 1, "action": "click"}).status_code
            == 204
        )


def test_repeated_evaluation_reports_cache_hit_without_a_provider_call() -> None:
    model = Model("accepted")
    with TestClient(configured_app(model)) as client:
        body = {"query": "mystery", "delivery": "final"}
        first = client.post("/api/v1/evaluation/search", json=body).json()
        repeated = client.post("/api/v1/evaluation/search", json=body).json()

    assert first["trace"]["model_calls"] == model.calls == 1
    assert repeated["trace"]["model_calls"] == 0
    rewrite = repeated["trace"]["repair_steps"][1]
    assert rewrite["cached"] and rewrite["model"] == "actual-test-model"
    assert rewrite["input_tokens"] == rewrite["output_tokens"] == 0
    assert first["groups"] == repeated["groups"]
