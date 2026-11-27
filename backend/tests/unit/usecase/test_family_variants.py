import asyncio

import pytest

from app.repository.memory.uow import MemoryStore
from app.usecase.dto import Catalog, Category, Family, Position, Vendor
from app.usecase.family_variants import Facet, FamilyVariants


def service() -> FamilyVariants:
    store = MemoryStore()
    store.state.catalog.content = Catalog(
        vendors=(Vendor(slug="v", name="V"),),
        categories=(Category(id=1, name="Systems", parent_id=None),),
        families=tuple(
            Family(id=i, name=str(i), vendor="v", category_id=1, product_type="software")
            for i in (1, 2)
        ),
        hardware_families={},
    )
    for i, values in ((30, ["other"]), (10, ["one", "two"]), (20, ["two"])):
        store.state.catalog.positions[i] = Position(
            id=i,
            family_id=1,
            name=f"Offer {i}",
            price={10: 12345, 20: 0, 30: 500}[i],
            old_price=0,
            available=True,
            url=f"/{i}" if i == 10 else "",
            picture_url=None,
            description="",
            attributes={"version": values, "unrelated": ["one"]},
        )
    return FamilyVariants(store.transaction)


def test_exact_pair_full_facets_sorted_page_and_actual_prices() -> None:
    variants = service()
    page = asyncio.run(variants.execute(1, "version", "two", limit=1))
    assert page is not None and page.total == 2
    assert page.facets == [
        Facet("unrelated", ["one"], {"one": 3}),
        Facet("version", ["one", "other", "two"], {"one": 1, "other": 1, "two": 2}),
    ]
    full = asyncio.run(variants.execute(1))
    assert full and [r.id for r in full.positions] == [30, 10, 20]
    assert page.common_prefix == "Offer"
    row = page.positions[0]
    assert (row.id, row.price, row.url, row.attributes["version"]) == (
        10,
        123.45,
        "/10",
        "one, two",
    )
    next_page = asyncio.run(variants.execute(1, "version", "two", limit=1, offset=1))
    assert next_page is not None and next_page.positions[0].id == 20
    assert next_page.positions[0].price is None and next_page.positions[0].url is None
    for key, value in (("version", "TWO"), ("version", "tw"), ("missing", "one")):
        empty = asyncio.run(variants.execute(1, key, value))
        assert empty is not None and empty.total == 0 and not empty.positions
        assert empty.facets == page.facets
    beyond = asyncio.run(variants.execute(1, "version", "two", offset=2))
    assert beyond is not None and beyond.total == 2 and not beyond.positions


def test_unknown_and_empty_families_and_unpaired_filter() -> None:
    variants = service()
    assert asyncio.run(variants.execute(-123)) is None
    empty = asyncio.run(variants.execute(2))
    assert empty is not None and empty.total == 0 and empty.facets == []
    with pytest.raises(ValueError):
        asyncio.run(variants.execute(1, "version"))
