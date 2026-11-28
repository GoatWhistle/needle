import asyncio
from collections.abc import Sequence
from dataclasses import replace

import pytest

from app.domain.search import PlannedResults, RankedFamily, ResultGroup, SearchCatalog, SearchFamily
from app.repository.memory.state import MemoryState
from app.repository.memory.view import MemoryView
from app.usecase.buyer_context import BuyerContext
from app.usecase.dto import Position, UpsellRule
from app.usecase.merchandising import Merchandising

PLATFORM = "Совместимая архитектура/платформа"
REQUIRED = {PLATFORM: ["x86-64", "ARMv8"], "Версия": ["12"]}
RULE = UpsellRule(category_id=1, needed_category_id=2, reason="Резервирование", origin="catalog")


def offer(
    family: int,
    variant: int,
    attributes: dict[str, list[str]],
    price: int = 100,
    stock: bool = True,
    name: str = "",
) -> Position:
    return Position(
        id=family * 10 + variant,
        family_id=family,
        name=name,
        url="",
        description="",
        price=price,
        old_price=0,
        available=stock,
        picture_url=None,
        attributes=attributes,
    )


def fixture(offers: list[Position]) -> tuple[Merchandising, MemoryView]:
    families = {
        p.family_id: SearchFamily(
            id=p.family_id,
            name=str(p.family_id),
            vendor="vendor",
            vendor_name="Vendor",
            category_id=1 if p.family_id in {1, 9} else 2,
            category="",
            product_type="software",
            description="",
            variant_count=1,
            available_count=int(p.price > 0 and p.available),
            popularity=-float(p.family_id),
            margin=0,
        )
        for p in offers
    }
    state = MemoryState()
    state.catalog.positions = {p.id: p for p in offers}
    state.upsell.rules = [RULE]
    return Merchandising(SearchCatalog(families, {}, {})), MemoryView(state)


def group(fid: int) -> ResultGroup:
    return ResultGroup(label="results", families=(RankedFamily(id=fid, verdict="exact", score=1),))


def test_matching_offer_beyond_first_three_families_and_default_variant() -> None:
    offers = [
        offer(1, 1, {PLATFORM: ["Эльбрус (VLIW)"]}),
        offer(1, 2, REQUIRED, name="Voronezh"),
        offer(2, 1, {PLATFORM: ["x86-64"]}),
        offer(3, 1, {"Версия": ["12"]}),
        offer(4, 1, {PLATFORM: ["другое или отсутствует"]}),
        offer(5, 1, REQUIRED, stock=False),
        offer(5, 2, REQUIRED, price=0),
        offer(5, 3, {PLATFORM: ["ARMv8"]}),
        offer(5, 4, {PLATFORM: ["armv8", "x86-64"], "Версия": ["8"]}),
    ]
    display, view = fixture(offers)
    groups, blocks = asyncio.run(
        display.fill(view, PlannedResults(groups=(group(1),)), ["Voronezh"], 1)
    )
    products = groups[0].products
    assert [(p.family_id, p.position_id, p.role) for p in products] == [
        (1, 12, "exact"),
        (5, 54, "complement"),
    ]
    proof = products[1].compatibility
    assert proof and (
        proof.source_family_id,
        proof.source_position_id,
        proof.target_family_id,
        proof.target_position_id,
    ) == (1, 12, 5, 54)
    assert proof.rule_reason == RULE.reason
    assert proof.matched == {"platform": ["x86-64", "ARMv8"]}
    assert groups[0].shortfall == 3
    assert [p.family_id for p in blocks[0].products] == [2, 3, 4]


@pytest.mark.parametrize(
    "attrs",
    [
        {"Версия": ["12"]},
        {PLATFORM: ["не применяется"]},
        {PLATFORM: ["не указано"]},
        {PLATFORM: ["x86-64"], "Операционная система": ["Windows"]},
        {PLATFORM: ["x86-64"], "Версия ОС": ["11"]},
    ],
)
def test_incomplete_evidence_leaves_recommendation_in_block(attrs: dict[str, list[str]]) -> None:
    display, view = fixture(
        [offer(1, 1, attrs), offer(2, 1, {PLATFORM: ["x86-64"], "Версия": ["12"]})]
    )
    groups, blocks = asyncio.run(display.fill(view, PlannedResults(groups=(group(1),)), (), 1))
    assert [p.family_id for p in groups[0].products] == [1]
    assert [p.family_id for p in blocks[0].products] == [2]


def test_priced_result_suppresses_unpriced_across_groups() -> None:
    display, view = fixture([offer(1, 1, {}, price=0), offer(9, 1, {})])
    groups, _ = asyncio.run(
        display.fill(view, PlannedResults(groups=(group(1), group(9))), (), None)
    )
    assert [(g.shortfall, [p.role for p in g.products]) for g in groups] == [
        (4, []),
        (3, ["exact"]),
    ]
    groups, _ = asyncio.run(display.fill(view, PlannedResults(groups=(group(1),)), (), 1))
    assert [p.role for p in groups[0].products] == ["unpriced"]


def test_fill_caps_four_with_exact_then_replacement_then_verified_distinct_families() -> None:
    display, view = fixture([offer(fid, 1, REQUIRED) for fid in [1, 9, 2, 3, 4, 5]])
    planned = ResultGroup(
        label="results",
        families=(
            RankedFamily(id=1, verdict="exact", score=9),
            RankedFamily(id=9, verdict="substitute", score=2),
        ),
    )
    groups, _ = asyncio.run(display.fill(view, PlannedResults(groups=(planned,)), (), 1))
    assert [(p.family_id, p.role) for p in groups[0].products] == [
        (1, "exact"),
        (9, "replacement"),
        (2, "complement"),
        (3, "complement"),
    ]
    assert groups[0].shortfall == 2


def test_missing_rule_never_promotes_an_attribute_match() -> None:
    display, view = fixture([offer(1, 1, REQUIRED), offer(2, 1, REQUIRED)])
    view.state.upsell.rules.clear()
    groups, blocks = asyncio.run(display.fill(view, PlannedResults(groups=(group(1),)), (), 1))
    assert [p.family_id for p in groups[0].products] == [1]
    assert not blocks


class PromotionView(MemoryView):
    async def promotions(self, category_ids: Sequence[int]) -> list[int]:
        return [1, 9]


def test_matching_promoted_offer_replaces_the_card_and_keeps_the_family_out_of_promotions() -> None:
    cheapest = offer(1, 1, {"Версия": ["Орёл"], "Тип лицензии": ["Полная версия"]}, price=100)
    matched = replace(
        offer(
            1,
            2,
            {"Версия": ["Воронеж"], "Тип лицензии": ["Полная версия"]},
            price=200,
            name="Voronezh",
        ),
        old_price=300,
    )
    unavailable = offer(
        1, 3, {"Версия": ["Воронеж"], "Тип лицензии": ["Полная версия"]}, price=50, stock=False
    )
    other = replace(offer(9, 1, {}, price=150), old_price=250)
    display, view = fixture([cheapest, matched, unavailable, other])
    groups, blocks = asyncio.run(
        display.fill(PromotionView(view.state), PlannedResults(groups=(group(1),)), ["Воронеж"], 1)
    )
    (card,) = groups[0].products
    assert card.position_id == matched.id
    assert card.min_price_kopecks == cheapest.price
    (block,) = [block for block in blocks if block.kind == "promotion"]
    assert [p.family_id for p in block.products] == [9]
    assert block.products[0].min_price_kopecks is None


def test_matching_promoted_complement_keeps_its_compatibility_proof() -> None:
    main = offer(1, 1, REQUIRED)
    compatible = offer(2, 1, REQUIRED)
    promoted = replace(offer(2, 2, REQUIRED, price=200, name="Server"), old_price=300)
    incompatible = replace(offer(2, 3, {PLATFORM: ["MIPS"]}, name="Server"), old_price=1000)
    display, view = fixture([main, compatible, promoted, incompatible])
    groups, _ = asyncio.run(display.fill(view, PlannedResults(groups=(group(1),)), ["Server"], 1))
    _, complement = groups[0].products
    assert complement.position_id == promoted.id
    assert complement.compatibility and complement.compatibility.target_position_id == promoted.id


def test_licence_anchors_compatibility_when_the_installation_disc_is_cheaper() -> None:
    windows = {"Операционная система": ["Windows"]}
    licence = offer(
        1,
        2,
        windows | {"Тип лицензии": ["Полная версия"]},
        price=450000,
        name="КриптоПро JCP 2.0, Лицензия на право использования",
    )
    disc = offer(
        1,
        3,
        {"Тип лицензии": ["Дистрибутив"], "Тип поставки": ["физическая"]},
        price=102500,
        name="КриптоПро JCP 2.0, Дистрибутив на CD",
    )
    companions = [offer(fid, 1, windows) for fid in [2, 3, 4]]
    display, view = fixture([licence, disc, *companions])
    buyer = BuyerContext(None, display.catalog)
    groups, _ = asyncio.run(
        display.fill(
            view, PlannedResults(groups=(group(1),)), ["криптопро", "jcp", "2", "0"], 1, buyer
        )
    )
    primary, *supplements = groups[0].products
    assert primary.position_id == licence.id
    assert len(supplements) == 3
    for supplement in supplements:
        assert supplement.compatibility
        assert supplement.compatibility.source_position_id == licence.id
        assert supplement.compatibility.matched == {"os": ["Windows"]}


@pytest.mark.parametrize("explicit", [False, True])
def test_requested_source_preserves_four_priced_replacements(explicit: bool) -> None:
    source = offer(1, 1, {}, stock=False)
    display, view = fixture([source, *(offer(i, 1, {}) for i in (2, 3, 4, 5))])
    planned = PlannedResults(
        groups=(
            ResultGroup(
                label="results",
                families=tuple(
                    RankedFamily(id=i, verdict="substitute", score=1) for i in (2, 3, 4, 5)
                ),
            ),
        ),
        requested_family_id=1,
        explicit_replacement=explicit,
    )
    groups, blocks = asyncio.run(display.fill(view, planned, (), 1))
    results = groups[0].products
    assert [(p.family_id, p.role) for p in results if p.available] == [
        (i, "replacement") for i in (2, 3, 4, 5)
    ]
    assert groups[0].shortfall == 0
    if explicit:
        assert len(results) == 4
        requested = next(block for block in blocks if block.kind == "requested").products[0]
    else:
        assert len(results) == 5
        requested = results[0]
    assert requested.role == "requested" and requested.position_id == source.id


def test_minimum_price_excludes_renewals_from_a_new_license_card() -> None:
    new = offer(1, 1, {"Тип лицензии": ["Базовая"]}, price=50000)
    renewal = offer(1, 2, {"Тип лицензии": ["Продление"]}, price=10000)
    display, _ = fixture([new, renewal])
    assert display.product(new, "exact", [new, renewal]).min_price_kopecks is None
