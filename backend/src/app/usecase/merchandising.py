from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace
from itertools import batched

from app.domain.catalog import available, promotion, representative
from app.domain.category_intent import capable_families
from app.domain.search import Intent, PlannedResults, SearchCatalog
from app.domain.upsell import compatibility_attributes, complementary, coverage
from app.usecase.buyer_context import BuyerContext
from app.usecase.dto import Position, UpsellRule
from app.usecase.interface.catalog_view import CatalogView
from app.usecase.position_price import minimum_price
from app.usecase.search_results import Block, CompatibilityProof, Group, Product
from app.usecase.vendor_verified import vendor_verified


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
            positions = offers[id_]
            candidates = [p for p in positions if promotion(p)] if sale else positions
            if not candidates:
                continue
            family = self.catalog.families[id_]
            p = (
                buyer.choose(candidates, attributes)
                if buyer
                else representative(
                    candidates,
                    attributes,
                    identity=f"{family.name} {family.vendor_name} {family.vendor}",
                )
            )
            result[id_] = self.product(
                p, verdicts.get(id_, "exact") if verdicts else "exact", positions
            )
        return result

    def product(self, p: Position, verdict: str, positions: Sequence[Position] = ()) -> Product:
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
            min_price_kopecks=minimum_price(p, positions, f.product_type == "software"),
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
                    vendor_fallback=group.vendor_fallback,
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
        *,
        prepared: tuple[list[Group], list[Block]] | None = None,
        intent: Intent | None = None,
    ) -> tuple[list[Group], list[Block]]:
        groups, extra = prepared or (await self.groups(view, planned, attrs, buyer, primary_id), [])
        primary = next((p for g in groups for p in g.products if p.family_id == primary_id), None)
        if (
            primary_id is not None
            and primary is None
            and (prepared is None or primary_id == planned.requested_family_id)
        ):
            primary = (await self.products(view, [primary_id], attrs, buyer=buyer)).get(primary_id)
        sources: list[Product | None] = []
        for group in groups:
            lead = group.products[0] if group.products else None
            sources.append(lead if group.license_checked else primary or lead)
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
            allow_supplements = not (
                group.license_checked or planned.explicit_replacement or planned.purpose_scoped
            )
            if source and shortfall and allow_supplements:
                priced.extend(await self.supplements(view, source, rules, priced, shortfall, attrs))
            fallback = [
                replace(p, role="unpriced")
                for p in group.products
                if not p.available and p.verdict in {"exact", "substitute"}
            ][:4]
            filled.append(replace(group, products=priced or fallback, shortfall=shortfall))
        if any(p.available for g in filled for p in g.products):
            filled = [replace(g, products=[p for p in g.products if p.available]) for g in filled]
        shown = {p.family_id for g in filled for p in g.products}
        shown.update(p.family_id for block in extra for p in block.products)
        blocks = (
            []
            if planned.explicit_replacement
            else await self.recommendations(view, leads, shown, rules, intent)
        )
        if primary and primary.family_id == planned.requested_family_id:
            requested = replace(primary, role="requested")
            if planned.explicit_replacement:
                blocks.append(Block(kind="requested", reason="", products=[requested]))
            elif not primary.available and filled:
                alternatives = [p for p in filled[0].products if p.family_id != primary.family_id]
                filled[0] = replace(filled[0], products=[requested, *alternatives])
        return filled, extra + blocks

    async def supplements(
        self,
        view: CatalogView,
        source: Product,
        rules: Sequence[UpsellRule],
        priced: Sequence[Product],
        limit: int,
        attrs: Sequence[str],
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
                    positions = by_family[fid]
                    proofs = {
                        p.id: matched
                        for p in positions
                        if (matched := coverage(required, p.attributes))
                    }
                    if not proofs:
                        continue
                    family = self.catalog.families[fid]
                    p = representative(
                        [p for p in positions if p.id in proofs],
                        attrs,
                        identity=f"{family.name} {family.vendor_name} {family.vendor}",
                    )
                    proof = CompatibilityProof(
                        source_family_id=source.family_id,
                        source_position_id=source.position_id,
                        target_family_id=fid,
                        target_position_id=p.id,
                        rule_reason=rule.reason,
                        matched=proofs[p.id],
                    )
                    result.append(
                        replace(
                            self.product(p, "complement", positions),
                            role="complement",
                            compatibility=proof,
                        )
                    )
                    excluded.add(fid)
                    if len(result) == limit:
                        return result
        return result

    async def recommendations(
        self,
        view: CatalogView,
        leads: Sequence[Product],
        shown: set[int],
        rules: Sequence[UpsellRule],
        intent: Intent | None = None,
    ) -> list[Block]:
        if not leads:
            return []
        categories = [p.category_id for p in leads]
        blocks = await vendor_verified(self.products, view, leads, shown)
        for rule in rules:
            ids = complementary(
                tuple(self.catalog.families.values()), rule.needed_category_id, shown, 3
            )
            if ids:
                products = await self.products(view, ids, ())
                blocks.append(
                    Block(
                        kind="complements",
                        reason=rule.reason,
                        products=list(products.values()),
                        reason_code=f"{rule.category_id}_{rule.needed_category_id}",
                    )
                )
                shown.update(products)
        sale = await self.scoped_promotions(view, categories, shown, intent)
        products = await self.products(view, sale, (), sale=True) if sale else {}
        if products:
            blocks.append(Block(kind="promotion", reason="", products=list(products.values())))
        return blocks

    async def scoped_promotions(
        self,
        view: CatalogView,
        categories: list[int],
        shown: set[int],
        intent: Intent | None,
    ) -> list[int]:
        allowed = None
        if intent is not None:
            if intent.scopes:
                allowed = {
                    id_ for scope in intent.scopes for id_ in capable_families(scope, self.catalog)
                }
            elif intent.category_id is not None and intent.family_id is None:
                categories = [intent.category_id]
            else:
                return []
        return [
            id_
            for id_ in await view.promotions(categories)
            if id_ not in shown and (allowed is None or id_ in allowed)
        ]
