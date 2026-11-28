import asyncio
from dataclasses import replace

import pytest
from tests.unit.usecase.test_search_repair import setup

from app.adapter.analyst.llm import LlmFailureAnalyst
from app.adapter.enrichment.llm import LlmFamilyEnricher
from app.adapter.intent.llm import LlmIntentParser
from app.adapter.intent.rewrite import LlmQueryRewriter
from app.adapter.judge.llm import LlmCandidateJudge
from app.domain.inference import Completion, JsonSchema, StructuredRequest, Tier, Usage
from app.domain.search import Intent, SearchFamily
from app.repository.memory.uow import MemoryStore
from app.usecase.interface.tasks import Diagnosis, FamilyFacts, Verdict
from app.usecase.search_repair import SearchRepair
from app.usecase.search_results import SearchResult
from app.usecase.task_execution import CacheMiss, TaskExecutor, TaskFailure

FAMILY = SearchFamily(
    id=3,
    name="Alpha OS 10",
    vendor="alpha",
    vendor_name="Alpha",
    category_id=5,
    category="Systems",
    product_type="OS",
    description="Operating system called Alpha Desktop.",
    variant_count=1,
    available_count=1,
    popularity=0,
    margin=0,
    attributes=("x86",),
)
FAMILIES = (FAMILY, replace(FAMILY, id=4, vendor="beta", category_id=6))
INTENT = {
    "family_id": 3,
    "vendor": "alpha",
    "category_id": 5,
    "attributes": ["10"],
    "confidence": 0.7,
}
FACTS = {
    "family_id": 3,
    "purpose": "Operating system",
    "attributes": ["x86"],
    "synonyms": ["Alpha Desktop"],
}
USAGE = Usage("model", 19, 85, 11)


class Fixture:
    def __init__(self, output: JsonSchema, *, delay: bool = False) -> None:
        self.store = MemoryStore()
        self.output = output
        self.requests: list[StructuredRequest] = []
        self.delay = delay
        self.executor = TaskExecutor(
            self, self.store.transaction, {tier: USAGE.model for tier in Tier}, 0.01 if delay else 1
        )

    async def complete(self, request: StructuredRequest) -> Completion:
        self.requests.append(request)
        assert not self.store.lock.locked()
        if self.delay:
            await asyncio.Event().wait()
        return Completion(self.output, USAGE)


def test_cache_is_scoped_to_task_model_and_catalog_facts() -> None:
    fixture = Fixture(INTENT)
    parser = LlmIntentParser(fixture.executor)
    previous = Intent(normalized="alpha os")
    first = asyncio.run(parser.parse("Alpha", previous, FAMILIES))
    assert first.value == Intent(
        normalized="alpha os",
        vendor="alpha",
        family_id=3,
        category_id=5,
        attributes=("10",),
        confidence=0.7,
    )
    assert first.usage == USAGE and not first.cached
    second = asyncio.run(parser.parse("Alpha", previous, FAMILIES))
    assert second.cached and second.usage == Usage("model", input_tokens=0, output_tokens=0)
    asyncio.run(parser.parse("Alpha", previous, (replace(FAMILY, available_count=0),)))
    assert len(fixture.requests) == 2
    key, stored = next(iter(fixture.store.state.cache.answers.items()))
    fixture.store.state.cache.answers[key] = replace(stored, output={})
    with pytest.raises(TaskFailure) as failure:
        asyncio.run(parser.parse("Alpha", previous, FAMILIES))
    assert failure.value.model_calls == 0 and failure.value.usage is None
    fixture.executor.models[Tier.FAST] = "other"
    asyncio.run(parser.parse("Alpha", previous, FAMILIES))
    assert len(fixture.requests) == 3


@pytest.mark.parametrize(
    "bad",
    [
        {"vendor": "beta"},
        {"category_id": 6},
        {"family_id": 9},
        {"attributes": ["11"]},
        {"attributes": ["1"]},
        {"confidence": True},
        {"confidence": 2},
        {"extra": "field"},
    ],
)
def test_intent_rejects_mismatched_or_malformed_facts(bad: JsonSchema) -> None:
    fixture = Fixture(INTENT | bad)
    with pytest.raises(TaskFailure) as failure:
        asyncio.run(
            LlmIntentParser(fixture.executor).parse("Alpha", Intent(normalized="alpha"), FAMILIES)
        )
    assert failure.value.model_calls == 1 and failure.value.usage == USAGE
    assert not fixture.store.state.cache.answers


def test_judge_covers_each_candidate_once() -> None:
    rows = [{"family_id": 3, "verdict": "exact"}, {"family_id": 4, "verdict": "irrelevant"}]
    fixture = Fixture({"verdicts": rows})
    judge = LlmCandidateJudge(fixture.executor)
    answer = asyncio.run(judge.judge("Alpha", FAMILIES))
    assert answer.value == (Verdict(3, "exact"), Verdict(4, "irrelevant"))
    fixture.output = {"verdicts": [rows[0], rows[0]]}
    with pytest.raises(TaskFailure):
        asyncio.run(judge.judge("Different", FAMILIES))


def test_timeout_reports_attempt_without_token_estimate() -> None:
    fixture = Fixture({}, delay=True)
    with pytest.raises(TaskFailure) as failure:
        asyncio.run(LlmCandidateJudge(fixture.executor).judge("Alpha", FAMILIES))
    assert failure.value.model == USAGE.model
    assert failure.value.model_calls == 1 and failure.value.usage is None
    assert not fixture.store.state.cache.answers


def test_enrichment_requires_complete_grounded_batch() -> None:
    fixture = Fixture({"families": [FACTS]})
    adapter = LlmFamilyEnricher(fixture.executor)
    answer = asyncio.run(adapter.enrich((FAMILY,)))
    assert answer.value == (FamilyFacts(3, "Operating system", ("x86",), ("Alpha Desktop",)),)
    with pytest.raises(TaskFailure):
        asyncio.run(adapter.enrich(FAMILIES))
    for bad in ({"synonyms": ["Windows"]}, {"attributes": ["11"]}, {"purpose": "3D modeling"}):
        fixture.output = {"families": [FACTS | bad]}
        with pytest.raises(TaskFailure):
            asyncio.run(adapter.enrich((replace(FAMILY, available_count=0),)))


def test_analyst_validates_causes_availability_and_observed_phrase() -> None:
    proposal = {"cause": "not_found", "family_id": 3, "synonym": "alpha os"}
    fixture = Fixture(proposal)
    analyst = LlmFailureAnalyst(fixture.executor)
    assert asyncio.run(analyst.analyze(("Need Alpha OS",), FAMILIES)).value == Diagnosis(
        "not_found", "alpha os", 3
    )
    for bad in (
        {"cause": "unknown"},
        {"cause": "unavailable", "synonym": None},
        {"family_id": 99},
        {"synonym": "alpha os pro"},
    ):
        fixture.output = proposal | bad
        with pytest.raises(TaskFailure):
            asyncio.run(analyst.analyze(("Alpha OS",), FAMILIES))


def test_cache_only_search_reads_valid_results_and_never_calls_transport() -> None:
    fixture = Fixture(INTENT)
    parser = LlmIntentParser(fixture.executor)
    previous = Intent(normalized="alpha os")
    first = asyncio.run(parser.parse("Alpha", previous, FAMILIES))
    fixture.executor.cache_only = True
    assert asyncio.run(parser.parse("Alpha", previous, FAMILIES)).value == first.value
    with pytest.raises(CacheMiss) as missed:
        asyncio.run(parser.parse("Beta", previous, FAMILIES))
    assert len(fixture.requests) == 1 and missed.value.model_calls == 0


def test_configured_model_alias_replays_actual_provider_model() -> None:
    fixture = Fixture(INTENT)
    fixture.executor.models[Tier.FAST] = "alias"
    parser = LlmIntentParser(fixture.executor)
    first = asyncio.run(parser.parse("Alpha", Intent(normalized="alpha"), FAMILIES))
    replay = asyncio.run(parser.parse("Alpha", Intent(normalized="alpha"), FAMILIES))
    assert first.usage.model == replay.usage.model == "model"
    assert replay.cached and len(fixture.requests) == 1


def test_deadline_while_reading_cache_records_zero_provider_attempts() -> None:

    catalog, initial, _ = setup()
    fixture = Fixture({})
    repair = SearchRepair(catalog, LlmQueryRewriter(fixture.executor))

    async def run() -> None:
        async def rerun(intent: Intent) -> SearchResult:
            raise AssertionError

        async with fixture.store.lock:
            result = await repair.run(repair.prepare(initial, enabled=True), rerun, deadline_s=0.01)
        assert result.trace["repair_steps"][-1]["reason"] == "timeout"
        assert result.trace["model_calls"] == 0 and not fixture.requests

    asyncio.run(run())
