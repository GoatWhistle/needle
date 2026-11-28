import asyncio
import json
from collections.abc import Mapping
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from tests.unit.usecase.test_online_search import card

from app.domain.errors import ModelFailure
from app.domain.inference import Completion, Effort, JsonSchema, StructuredRequest, Tier, Usage
from app.domain.normalization import normalize
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog
from app.repository.memory.uow import MemoryStore
from app.task_runtime import build_model_search
from app.usecase.dto import Position
from app.usecase.search import Search

MODELS = {Tier.FAST: "test", Tier.SMART: "test"}


class Model:
    models: Mapping[Tier, str] = MODELS

    def __init__(
        self, output: JsonSchema | Exception, *, read_output: JsonSchema | None = None
    ) -> None:
        self.output = output
        self.read_output = read_output
        self.calls: list[StructuredRequest] = []

    async def complete(self, request: StructuredRequest) -> Completion:
        self.calls.append(request)
        if isinstance(self.output, Exception):
            raise self.output
        output = self.output
        if "rewrite" in request.schema["properties"]:
            output = self.read_output or {
                "task": None,
                "vendor": None,
                "product": None,
                "rewrite": "",
                "constraints": [],
                "abstain": False,
            }
        return Completion(output, Usage("test", 5, 23, 7))


def engine(model: Model, confidence: float = 0.98, *, family_id: int | None = None) -> Search:
    cards = {i: card(i) for i in range(1, 8)}
    store = MemoryStore()
    for family in cards.values():
        id_ = family.id
        store.state.catalog.positions[id_] = Position(
            id=id_,
            family_id=id_,
            name=family.name,
            description="",
            url="",
            price=100,
            old_price=0,
            available=True,
            picture_url=None,
            attributes={"Тип лицензии": ["Продление" if id_ == 7 else "Полная версия"]},
        )
    lexical = Mock()
    lexical.search.return_value = [Hit(id=i, kind="family", score=1.0) for i in cards]
    vectors = Mock()
    vectors.search.return_value = []
    encoder = AsyncMock()
    encoder.embed_queries.return_value = [[1.0]]

    def assemble(intent: Intent, _: list[Hit], catalog: SearchCatalog) -> PlannedResults:
        ranked = tuple(
            RankedFamily(id=i, verdict="exact", score=10 - i) for i in (1, 2, 3, 4, 5, 6)
        )
        return PlannedResults(
            groups=(
                ResultGroup(
                    label="results",
                    families=ranked[:4],
                    candidates=ranked,
                    named_vendor="acme",
                ),
            )
        )

    catalog = SearchCatalog(cards, {})
    return Search(
        catalog,
        lexical,
        lexical,
        vectors,
        Mock(),
        encoder,
        store.transaction,
        lambda query, _: Intent(
            normalized=query, vendor="acme", confidence=confidence, family_id=family_id
        ),
        assemble,
        model_search=build_model_search(model, store.transaction, catalog, 1),
    )


def selection(*ids: int, abstain: bool = False) -> JsonSchema:
    return {"abstain": abstain, "picks": [{"id": id_, "reason": "Relevant"} for id_ in ids]}


def test_grounded_selection_keeps_order_and_fills_after_licence_rejection() -> None:
    model = Model(selection(7, 3, 999, 3, 2))
    result = asyncio.run(engine(model).execute("acme new licence", uuid4()))

    assert [p.family_id for p in result.groups[0].products] == [3, 2, 1, 4]
    assert result.trace["model_fill_ids"] == [1, 4]
    assert result.trace["model_calls"] == 2
    ground = next(step for step in result.trace["steps"] if step["name"] == "ground")
    assert ground["dropped"] == [
        {"id": 999, "reason": "not_candidate"},
        {"id": 3, "reason": "duplicate"},
    ]
    verified = next(
        step for step in result.trace["steps"] if step["name"] == "model_grounded_results"
    )
    assert verified["not_shown_ids"] == [7]


def test_abstention_uses_identical_rules_result() -> None:
    search = engine(Model(selection(abstain=True)))
    online = asyncio.run(search.execute("acme", uuid4()))
    rules = asyncio.run(search.execute("acme", uuid4(), use_model=False))

    assert online.groups == rules.groups
    assert online.trace["model_fallback"] == "abstain"
    assert rules.trace["model_fallback"] == "model_disabled"


def test_provider_failure_uses_identical_rules_result() -> None:
    model = Model(ModelFailure("provider offline"))
    search = engine(model, confidence=0.3)
    online = asyncio.run(search.execute("backup", uuid4()))
    rules = asyncio.run(search.execute("backup", uuid4(), use_model=False))

    assert online.groups == rules.groups
    assert online.trace["model_fallback"] == "provider_failure"
    assert len(model.calls) == 1


def test_timeout_uses_identical_rules_result() -> None:
    search = engine(Model(TimeoutError()))
    online = asyncio.run(search.execute("acme", uuid4()))
    rules = asyncio.run(search.execute("acme", uuid4(), use_model=False))

    assert online.groups == rules.groups
    assert online.trace["model_fallback"] == "timeout"


def test_invalid_reading_stops_before_selection() -> None:
    model = Model(
        selection(1),
        read_output={
            "task": "unlisted scope",
            "vendor": None,
            "product": None,
            "rewrite": "backup",
            "constraints": [],
            "abstain": False,
        },
    )
    search = engine(model, confidence=0.3)
    online = asyncio.run(search.execute("backup", uuid4()))
    rules = asyncio.run(search.execute("backup", uuid4(), use_model=False))

    assert online.groups == rules.groups
    assert online.trace["model_fallback"] == "invalid_output"
    assert len(model.calls) == 1


@pytest.mark.parametrize("family_id", [None, 1], ids=["vendor", "family"])
def test_confident_search_reads_original_and_retrieves_the_model_rewrite(
    family_id: int | None,
) -> None:
    query = "acme"
    rewrite = "acme disk backup"
    model = Model(
        selection(3),
        read_output={
            "task": None,
            "vendor": "acme",
            "product": None,
            "rewrite": rewrite,
            "constraints": [],
            "abstain": False,
        },
    )
    search = engine(model, family_id=family_id)
    lexical = Mock()
    lexical.search.side_effect = [
        [Hit(id=1, kind="family", score=1.0)],
        [Hit(id=7, kind="family", score=1.0)],
    ]
    search.lexical = lexical

    result = asyncio.run(search.execute(query, uuid4()))

    assert all(call.effort == Effort.MEDIUM for call in model.calls)
    assert model.calls[0].system == model.calls[1].system
    read, select = (json.loads(request.prompt) for request in model.calls)
    assert read["query"] == select["query"] == query
    assert read["catalog"]["vendors"]
    assert select["reading"]["rewrite"] == rewrite
    assert [call.args[0] for call in lexical.search.call_args_list] == [query, normalize(rewrite)]
    assert {1, 7} <= {card["id"] for card in select["candidates"]}
    assert result.trace["model_calls"] == 2
    if family_id is not None:
        assert result.groups[0].products[0].family_id == family_id
        assert result.trace["model_selected_ids"] == [3]
        assert family_id in result.trace["model_fill_ids"]
