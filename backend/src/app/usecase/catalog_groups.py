from collections.abc import Sequence

from app.domain.search import PlannedResults, SearchCatalog
from app.domain.supplier_selection import select_suppliers
from app.usecase.buyer_context import BuyerContext
from app.usecase.search_results import Group, Product


def group_cards(
    planned: PlannedResults,
    products: dict[int, Product],
    catalog: SearchCatalog,
    attrs: Sequence[str],
    buyer: BuyerContext | None,
    primary_id: int | None,
) -> list[Group]:
    result = []
    for group in planned.groups:
        families = group.families
        if group.model_ordered:
            ready = [f for f in group.candidates if f.id in products and products[f.id].available]
            families = select_suppliers(
                ready, catalog, group.named_vendor, prefer_three=group.prefer_three
            )
        cards = [products[f.id] for f in families if f.id in products]
        if buyer and not group.model_ordered:
            cards = buyer.order_group(group, cards, attrs, primary_id)
        result.append(
            Group(
                label=group.label,
                vendor_fallback=group.vendor_fallback,
                category_id=group.category_id,
                shortfall=group.shortfall,
                products=cards,
            )
        )
    return result
