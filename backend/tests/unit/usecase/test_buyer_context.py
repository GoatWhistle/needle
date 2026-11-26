from dataclasses import replace

from app.domain.buyer import Buyer
from app.domain.search import RankedFamily, ResultGroup, SearchCatalog, SearchFamily
from app.usecase.buyer_context import BuyerContext
from app.usecase.dto import Customer, Position
from app.usecase.merchandising import Merchandising

OFFER = Position(
    id=10,
    family_id=1,
    name="Editor",
    price=100,
    old_price=0,
    available=True,
    picture_url=None,
    url="",
    description="",
    attributes={},
)
FAMILY = SearchFamily(
    id=1,
    name="Editor",
    category_id=1,
    category="software",
    vendor="v",
    vendor_name="V",
    product_type="software",
    description="",
    variant_count=1,
    available_count=1,
    popularity=0,
    margin=0,
)


def test_segment_uses_typed_fields_and_ignores_unspecified_or_education() -> None:
    assert (
        Buyer("corporate", frozenset()).evidence({"Размер организации": ["Крупный бизнес"]})[0] == 1
    )
    assert Buyer("smb", frozenset()).evidence({"Размер организации": ["Крупный бизнес"]})[0] < 0
    buyer = Buyer("government", frozenset())
    assert buyer.evidence({"Тип организации": ["Академическая"], "Пользователь": ["Юрлицо"]})[0] < 0
    assert buyer.evidence(
        {"Пользователь": ["не определено"], "Свободный текст": ["Государственная"]}
    ) == (0, {})
    assert (
        Buyer("individual", frozenset()).evidence(
            {"Пользователь": ["Физлицо"], "Тип организации": ["Для дома"]}
        )[0]
        == 2
    )


def test_offer_selection_respects_explicit_attributes_availability_and_anonymous_smb() -> None:
    ctx = BuyerContext(None, SearchCatalog({}, {}))
    basic = replace(OFFER, name="Editor Standard")
    business = replace(OFFER, id=11, attributes={"Размер организации": ["Малый и средний бизнес"]})
    assert ctx.choose([basic, business], ()) == business
    assert ctx.offers[-1]["matched"] == business.attributes
    assert ctx.choose([basic, business], ("Standard",)) == basic
    assert ctx.choose([basic, replace(business, price=0)], ()) == basic
    assert ctx.choose([basic, replace(business, available=False)], ()) == basic


def test_history_and_segment_tiebreak_only_within_relevance_and_verdict() -> None:
    catalog = SearchCatalog({i: replace(FAMILY, id=i, vendor=f"v{i}") for i in range(1, 7)}, {})
    customer = Customer(id=1, name="Buyer", segment="individual", purchases=(3, 99), synthetic=True)
    ctx = BuyerContext(customer, catalog)
    display = Merchandising(catalog)
    products = [
        display.product(replace(OFFER, id=i, family_id=i), "exact" if i < 5 else "substitute")
        for i in range(1, 7)
    ]
    group = ResultGroup(
        label="results",
        families=tuple(
            RankedFamily(id=i, verdict="exact" if i < 5 else "substitute", score=3 if i < 4 else 1)
            for i in range(1, 7)
        ),
    )
    products[5] = replace(products[5], attributes={"Пользователь": ["Физлицо"]})
    ordered = ctx.order_group(group, products, (), 1)
    assert [p.family_id for p in ordered] == [1, 3, 2, 4, 6, 5]
    assert ctx.order[-1]["evidence"][1]["purchased_vendor"]
    assert ctx.order_group(group, products, (), 2)[1] == products[1]
    products[1] = replace(products[1], position_name="Editor Pro")
    assert ctx.order_group(group, products, ("pro",), 1)[1] == products[1]


def test_voronezh_licence_wins_over_voronezh_support_for_smb() -> None:
    ctx = BuyerContext(None, SearchCatalog({}, {}))
    support = replace(
        OFFER,
        id=517995,
        name="Astra Linux Special Edition 1.8, x86-64, Воронеж, тип Базовая, 12 мес.",
        price=560000,
        attributes={
            "Версия": ["Воронеж"],
            "Тип лицензии": ["Техподдержка"],
            "Размер организации": ["Малый и средний бизнес"],
        },
    )
    licence = replace(
        OFFER,
        id=487935,
        name="Astra Linux Special Edition 1.8, Усиленный (Воронеж), серверная",
        price=11650000,
        attributes={
            "Версия": ["Воронеж"],
            "Тип лицензии": ["Полная версия"],
            "Размер организации": ["Крупный бизнес"],
        },
    )
    other_edition = replace(
        licence, id=1, name="Astra Linux Special Edition Орёл", attributes={"Версия": ["Орёл"]}
    )
    assert ctx.choose([support, licence, other_edition], ("астра", "линукс", "воронеж")) == licence
    assert ctx.choose([support, licence], ("техническая", "поддержка")) == support


def test_smb_red_os_prefers_the_cheapest_licence_with_matching_buyer_evidence() -> None:
    family = replace(FAMILY, name="РЕД ОС", vendor="red-soft", vendor_name="РЕД СОФТ")
    catalog = SearchCatalog({family.id: family}, {})
    ctx = BuyerContext(None, catalog)
    support = replace(
        OFFER,
        id=447373,
        name="РЕД СОФТ РЕД ОС (техническая поддержка), неограниченного кол-ва ВМ",
        price=32025000,
        attributes={"Тип лицензии": ["Техподдержка"], "Пользователь": ["Юрлицо"]},
    )
    licence = replace(
        OFFER,
        id=542338,
        name="РЕД СОФТ РЕД ОС, Простая, неисключительная лицензия",
        price=2100000,
        attributes={"Пользователь": ["Юрлицо"]},
    )
    cheaper = replace(licence, id=600001, name="Простая, неисключительная лицензия", price=1900000)
    assert ctx.choose([support, licence, cheaper], ("ред", "ос")) == cheaper
    customer = Customer(id=1, name="Buyer", segment="corporate", purchases=(), synthetic=True)
    enterprise = BuyerContext(customer, catalog)
    assert enterprise.choose([support, licence, cheaper], ("ред", "ос")) == licence


def test_smb_sorts_the_hardware_group_by_offered_price() -> None:
    data = SearchCatalog({i: replace(FAMILY, id=i, product_type="hardware") for i in (1, 2, 3)}, {})
    products = [
        Merchandising(data).product(replace(OFFER, family_id=i, price=price), "exact")
        for i, price in ((1, 9000), (2, 1000), (3, 5000))
    ]
    group = ResultGroup(
        label="hardware",
        families=tuple(RankedFamily(id=i, verdict="exact", score=1.0) for i in data.families),
    )
    assert [
        p.price_kopecks
        for p in BuyerContext(None, data).order_group(group, products, ("сервер",), None)
    ] == [1000, 5000, 9000]
