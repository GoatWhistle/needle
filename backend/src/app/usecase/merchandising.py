from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace
from itertools import batched

from app.domain.catalog import available, representative
from app.domain.search import PlannedResults, SearchCatalog
from app.domain.upsell import compatibility_attributes, complementary, coverage
from app.usecase.buyer_context import BuyerContext
from app.usecase.dto import Position, UpsellRule
from app.usecase.interface.catalog_view import CatalogView
from app.usecase.search_results import Block, CompatibilityProof, Group, Product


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
        buyer: BuyerContext | None = None,
    ) -> dict[int, Product]:
        offers: dict[int, list[Position]] = defaultdict(list)
        for position in await view.positions(ids):
            offers[position.family_id].append(position)
        result = {}
        for id_ in ids:
            if id_ not in offers:
                continue
            p = (
                buyer.choose(offers[id_], attributes)
                if buyer
                else representative(offers[id_], attributes, sale=sale)
            )
            result[id_] = self.product(p, verdicts.get(id_, "exact") if verdicts else "exact")
        return result

    def product(self, p: Position, verdict: str) -> Product:
        f = self.catalog.families[p.family_id]
        return Product(
            family_id=p.family_id,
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
            in_stock=p.available,
            url=p.url,
            picture_url=p.picture_url,
            variant_count=f.variant_count,
            verdict=verdict,
        )

    async def groups(
        self,
        view: CatalogView,
        planned: PlannedResults,
        attrs: Sequence[str],
        buyer: BuyerContext | None = None,
        primary_id: int | None = None,
    ) -> list[Group]:
        roles = {f.id: f.verdict for g in planned.groups for f in g.families}
        products = await self.products(view, list(roles), attrs, verdicts=dict(roles), buyer=buyer)
        result = []
        for group in planned.groups:
            cards = [products[f.id] for f in group.families if f.id in products]
            if buyer:
                cards = buyer.order_group(group, cards, attrs, primary_id)
            result.append(
                Group(
                    label=group.label,
                    category_id=group.category_id,
                    shortfall=group.shortfall,
                    products=cards,
                )
            )
        return result

    async def fill(
        self,
        view: CatalogView,
        planned: PlannedResults,
        attrs: Sequence[str],
        primary_id: int | None,
        buyer: BuyerContext | None = None,
    ) -> tuple[list[Group], list[Block]]:
        groups = await self.groups(view, planned, attrs, buyer, primary_id)
        primary = next((p for g in groups for p in g.products if p.family_id == primary_id), None)
        if primary_id is not None and primary is None:
            primary = (await self.products(view, [primary_id], attrs, buyer=buyer)).get(primary_id)
        sources: list[Product | None] = []
        for group in groups:
            lead = group.products[0] if group.products else None
            sources.append(primary or lead)
        leads = [p for p in sources if p is not None]
        rules = await view.rules([p.category_id for p in leads]) if leads else []
        filled: list[Group] = []
        for group, source in zip(groups, sources, strict=True):
            priced = [
                replace(p, role="exact" if p.verdict == "exact" else "replacement")
                for p in group.products
                if p.available and p.verdict in {"exact", "substitute"}
            ][:4]
            shortfall = 4 - len(priced)
            if source and shortfall:
                priced.extend(await self.supplements(view, source, rules, priced, shortfall))
            fallback = [
                replace(p, role="unpriced")
                for p in group.products
                if not p.available and p.verdict in {"exact", "substitute"}
            ][:4]
            filled.append(replace(group, products=priced or fallback, shortfall=shortfall))
        if any(p.available for g in filled for p in g.products):
            filled = [replace(g, products=[p for p in g.products if p.available]) for g in filled]
        shown = {p.family_id for g in filled for p in g.products}
        return filled, await self.recommendations(view, leads, shown, rules)

    async def supplements(
        self,
        view: CatalogView,
        source: Product,
        rules: Sequence[UpsellRule],
        priced: Sequence[Product],
        limit: int,
    ) -> list[Product]:
        required = compatibility_attributes(source.attributes)
        if not required.keys() & {"os", "platform"}:
            return []
        excluded = {source.family_id, *(p.family_id for p in priced)}
        result: list[Product] = []
        families = tuple(self.catalog.families.values())
        for rule in rules:
            if rule.category_id != source.category_id:
                continue
            ids = complementary(families, rule.needed_category_id, excluded, len(families))
            for batch in batched(ids, 16):
                by_family: dict[int, list[Position]] = defaultdict(list)
                for position in await view.positions(batch):
                    if available(position):
                        by_family[position.family_id].append(position)
                for fid in batch:
                    for p in by_family[fid]:
                        matched = coverage(required, p.attributes)
                        if matched:
                            proof = CompatibilityProof(
                                source_family_id=source.family_id,
                                source_position_id=source.position_id,
                                target_family_id=fid,
                                target_position_id=p.id,
                                rule_reason=rule.reason,
                                matched=matched,
                            )
                            result.append(
                                replace(
                                    self.product(p, "complement"),
                                    role="complement",
                                    compatibility=proof,
                                )
                            )
                            excluded.add(fid)
                            break
                    if len(result) == limit:
                        return result
        return result

    async def blocks(self, view: CatalogView, groups: Sequence[Group]) -> list[Block]:
        leads = [g.products[0] for g in groups if g.products]
        rules = await view.rules([p.category_id for p in leads]) if leads else []
        return await self.recommendations(
            view, leads, {p.family_id for g in groups for p in g.products}, rules
        )

    async def recommendations(
        self,
        view: CatalogView,
        leads: Sequence[Product],
        shown: set[int],
        rules: Sequence[UpsellRule],
    ) -> list[Block]:
        if not leads:
            return []
        categories = [p.category_id for p in leads]
        blocks = []
        for rule in rules:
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
