import asyncio
from dataclasses import replace
from uuid import uuid4

from app.domain.category_scope import Capability, CategoryScope, ScopeMatch
from app.domain.inference import Usage
from app.domain.license_constraints import parse_constraints
from app.domain.search import Intent, SearchCatalog, SearchFamily
from app.usecase.interface.tasks import Rewrite, TaskAnswer
from app.usecase.search_repair import SearchRepair
from app.usecase.search_results import Group, Product, SearchResult


class Rewriter:
    def __init__(self, value: Rewrite | None) -> None:
        self.value = value
        self.calls = 0

    async def rewrite(
        self,
        raw_query: str,
        preserved_constraints: Intent,
        scopes: tuple[str, ...],
        candidates: tuple[SearchFamily, ...],
    ) -> TaskAnswer[Rewrite | None]:
        self.calls += 1
        assert scopes == ("documents",) and candidates[0].id == 1
        return TaskAnswer(self.value, Usage("model-1", input_tokens=4, output_tokens=3), False)


def setup() -> tuple[SearchCatalog, SearchResult, Product]:
    family = SearchFamily(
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
    scope = CategoryScope(
        "documents", ("documents",), (), False, (Capability(1, "main", "feed", "fact"),)
    )
    catalog = SearchCatalog({1: family}, {}, scopes=(scope,))
    query = "documents"
    result = SearchResult(
        search_id=uuid4(),
        session_id=uuid4(),
        query=query,
        engine="smart",
        intent=Intent(
            normalized=query, scopes=(ScopeMatch("documents", None, None, None, "documents"),)
        ),
        ambiguous=False,
        first_category=None,
        category_vendor=None,
        groups=[],
        blocks=[],
        available_count=0,
        trace={
            "steps": [
                {"name": "hybrid_retrieval", "fused_ids": [1]},
                {"name": "category_scope", "nominated": ["documents"]},
            ]
        },
    )
    product = Product(
        family_id=1,
        position_id=3,
        name=family.name,
        position_name=family.name,
        vendor="Acme",
        vendor_slug="acme",
        category_id=2,
        category="Documents",
        product_type="software",
        attributes={"Тип лицензии": ["Полная версия"]},
        price_kopecks=100,
        old_price_kopecks=0,
        available=True,
        url="feed",
        picture_url=None,
        variant_count=1,
        verdict="exact",
        role="exact",
    )
    return catalog, result, product


def test_publishes_only_independently_verified_retrieved_offer() -> None:
    catalog, initial, product = setup()
    writer = Rewriter(Rewrite("Document Studio", "documents", 1, "catalog title"))
    repair = SearchRepair(catalog, writer)
    initial = repair.prepare(initial, enabled=True)
    assert initial.refinement_state == "eligible"
    calls = []

    async def retrieve(intent: Intent) -> SearchResult:
        calls.append(intent)
        return replace(
            initial,
            groups=[Group(label="", category_id=2, products=[product], shortfall=3)],
            available_count=1,
            intent=intent,
        )

    final = asyncio.run(repair.run(initial, retrieve, deadline_s=8))
    assert final.revision == 2 and final.refinement_state == "accepted"
    assert final.search_id == initial.search_id and len(calls) == writer.calls == 1
    steps = final.trace["repair_steps"]
    assert [s["step"] for s in steps] == ["detect", "rewrite", "retrieve", "check_fit", "verdict"]
    assert final.trace["model_calls"] == 1 and steps[1]["input_tokens"] == 4
    assert steps[4]["output_summary"]["after"] == [True, 1]


def test_nonpurchase_media_offer_cannot_publish_verified_family() -> None:
    catalog, initial, product = setup()
    repair = SearchRepair(catalog, Rewriter(Rewrite("Document Studio", "documents", 1, "title")))

    async def retrieve(intent: Intent) -> SearchResult:
        card = replace(product, position_name="Медиапакет")
        return replace(
            initial,
            intent=intent,
            groups=[Group(label="", category_id=2, products=[card], shortfall=3)],
        )

    final = asyncio.run(repair.run(repair.prepare(initial, enabled=True), retrieve, deadline_s=8))
    assert final.revision == 1 and final.groups == []


def test_abstention_unknown_scope_and_timeout_keep_initial_revision() -> None:
    catalog, initial, _ = setup()

    async def unexpected(intent: Intent) -> SearchResult:
        raise AssertionError("rejected rewrites cannot retrieve")

    for proposal, limit, reason in (
        (None, 8, "abstained"),
        (Rewrite("Document Studio", "unknown", 1, ""), 8, "ungrounded"),
        (Rewrite("Document Studio", "documents", 999, ""), 8, "ungrounded"),
        (None, 0, "timeout"),
    ):
        writer = Rewriter(proposal)
        repair = SearchRepair(catalog, writer)
        prepared = repair.prepare(initial, enabled=True)
        final = asyncio.run(repair.run(prepared, unexpected, deadline_s=limit))
        assert final.revision == 1 and final.refinement_state == "retained"
        steps = final.trace["repair_steps"]
        assert steps[-1]["reason"] == reason
        assert steps[2]["status"] == steps[3]["status"] == "skipped"
        assert writer.calls == int(limit > 0)


def test_verified_lead_cannot_hide_new_out_of_scope_product() -> None:
    catalog, initial, product = setup()
    catalog.families[2] = replace(catalog.families[1], id=2, name="Unrelated")
    repair = SearchRepair(catalog, Rewriter(Rewrite("Document Studio", "documents", 1, "title")))

    async def retrieve(intent: Intent) -> SearchResult:
        other = replace(product, family_id=2, position_id=4)
        return replace(
            initial,
            intent=intent,
            groups=[Group(label="", category_id=2, products=[product, other], shortfall=2)],
        )

    final = asyncio.run(repair.run(repair.prepare(initial, enabled=True), retrieve, deadline_s=8))
    assert final.revision == 1 and final.trace["repair_steps"][-1]["reason"] == "new_mismatch"


def test_unresolved_missing_name_has_no_reviewed_candidate_and_spends_zero() -> None:
    catalog, initial, _ = setup()
    missing = replace(initial.intent.scopes[0], missing_name="absent")
    initial = replace(initial, intent=replace(initial.intent, scopes=(missing,)))
    writer = Rewriter(None)
    initial = SearchRepair(catalog, writer).prepare(initial, enabled=True)
    assert initial.refinement_state == "unavailable" and writer.calls == 0


def test_retrieval_timeout_retains_completed_provider_accounting() -> None:
    catalog, initial, _ = setup()
    writer = Rewriter(Rewrite("Document Studio", "documents", 1, "catalog title"))
    repair = SearchRepair(catalog, writer)

    async def slow(intent: Intent) -> SearchResult:
        await asyncio.Event().wait()
        raise AssertionError

    final = asyncio.run(repair.run(repair.prepare(initial, enabled=True), slow, deadline_s=0.01))
    steps = final.trace["repair_steps"]
    assert final.revision == 1 and final.trace["model_calls"] == writer.calls == 1
    assert steps[1]["status"] == "accepted" and steps[1]["model"] == "model-1"
    assert steps[2]["reason"] == "timeout" and steps[3]["status"] == "skipped"


def test_equal_quality_and_vetoes_keep_rules() -> None:
    catalog, initial, _ = setup()
    writer = Rewriter(Rewrite("Document Studio", "documents", 1, "catalog title"))
    repair = SearchRepair(catalog, writer)

    async def same(intent: Intent) -> SearchResult:
        return initial

    for variant, enabled in [
        (replace(initial, engine="baseline"), True),
        (replace(initial, trace={**initial.trace, "literal": True}), True),
        (
            replace(
                initial,
                trace={
                    "steps": [*initial.trace["steps"], {"name": "ranking", "all_unavailable": True}]
                },
            ),
            True,
        ),
        (
            replace(
                initial, intent=replace(initial.intent, constraints=parse_constraints("renewal"))
            ),
            True,
        ),
        (initial, False),
    ]:
        prepared = repair.prepare(variant, enabled=enabled)
        assert prepared.refinement_state == "unavailable"
        assert asyncio.run(repair.run(prepared, same, deadline_s=8)).revision == 1
    assert writer.calls == 0
    result = asyncio.run(repair.run(repair.prepare(initial, enabled=True), same, deadline_s=8))
    assert result.trace["repair_steps"][-1]["reason"] == "no_improvement"
