from dataclasses import replace

from app.domain.catalog import promotion, representative
from app.usecase.dto import Position


def test_availability_precedes_attribute_match_and_sale_uses_real_discount() -> None:
    ordinary = Position(
        id=1,
        family_id=12,
        name="License",
        url="example",
        description="",
        price=5000,
        old_price=5000,
        available=True,
        picture_url=None,
        attributes={},
    )
    requested = replace(ordinary, id=2, attributes={"Редакция": ["Воронеж"]})
    sale = replace(ordinary, id=3, old_price=10000)
    offers = [replace(requested, id=4, price=0), ordinary, requested, sale]
    assert representative(offers, ["воронеж"]) == requested
    assert representative(offers, (), sale=True) == sale
    assert not promotion(ordinary)
    assert not promotion(offers[0])
