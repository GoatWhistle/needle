from collections import defaultdict
from collections.abc import Sequence

from app.domain.catalog import available, representative
from app.domain.search import PlannedResults, SearchCatalog
from app.domain.upsell import complementary
from app.usecase.dto import Position
from app.usecase.interface.catalog_view import CatalogView
from app.usecase.search_results import Block, Group, Product


class Merchandising:
    def __init__(self, catalog: SearchCatalog) -> None:
        self.catalog = catalog

    async def products(
        self,
        view: CatalogView,
        ids: Sequence[int],
        attributes: Sequence[str],
        *,
        verdicts: dict[int, str] | None = None,
        sale: bool = False,
    ) -> dict[int, Product]:
        offers: dict[int, list[Position]] = defaultdict(list)
        for position in await view.positions(ids):
            offers[position.family_id].append(position)
        result = {}
        for id_ in ids:
            if id_ not in offers:
                continue
            f = self.catalog.families[id_]
            p = representative(offers[id_], attributes, sale=sale)
            result[id_] = Product(
                family_id=id_,
                name=f.name,
                vendor=f.vendor_name,
                vendor_slug=f.vendor,
                category_id=f.category_id,
                category=f.category,
                product_type=f.product_type,
                position_id=p.id,
                position_name=p.name,
                attributes=p.attributes,
                price_kopecks=p.price,
                old_price_kopecks=p.old_price,
                available=available(p),
                url=p.url,
                picture_url=p.picture_url,
                variant_count=f.variant_count,
                verdict=verdicts.get(id_, "exact") if verdicts else "exact",
            )
        return result

    async def groups(
        self, view: CatalogView, planned: PlannedResults, attrs: Sequence[str]
    ) -> list[Group]:
        roles = {f.id: f.verdict for g in planned.groups for f in g.families}
        products = await self.products(view, list(roles), attrs, verdicts=dict(roles))
        return [
            Group(
                label=g.label,
                category_id=g.category_id,
                shortfall=g.shortfall,
                products=[products[f.id] for f in g.families if f.id in products],
            )
            for g in planned.groups
        ]

    async def blocks(self, view: CatalogView, groups: Sequence[Group]) -> list[Block]:
        leads = [g.products[0] for g in groups if g.products]
        if not leads:
            return []
        shown = {p.family_id for g in groups for p in g.products}
        categories = [p.category_id for p in leads]
        blocks = []
        for rule in await view.rules(categories):
            ids = complementary(
                tuple(self.catalog.families.values()), rule.needed_category_id, shown, 3
            )
            if ids:
                products = await self.products(view, ids, ())
                blocks.append(
                    Block(kind="complements", reason=rule.reason, products=list(products.values()))
                )
                shown.update(products)
        sale = await view.promotions(categories)
        if sale:
            products = await self.products(view, sale, (), sale=True)
            blocks.append(Block(kind="promotion", reason="", products=list(products.values())))
        return blocks
