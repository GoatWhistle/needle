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
