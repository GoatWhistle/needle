from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace

from app.domain.catalog import available, representative, synthetic_signals
from app.domain.search import SearchCatalog, SearchCategory, SearchFamily, Term
from app.repository.memory.state import MemoryState
from app.usecase.dto import LicenseOffer, Position, UpsellRule, VectorRecord, VendorRelation
from app.usecase.interface.storefront_offer import StorefrontOffer
from app.usecase.interface.variant_inventory import VariantOffer


class MemoryView:
    def __init__(self, state: MemoryState) -> None:
        self.state = state

    async def storefront_offers(self) -> list[StorefrontOffer]:
        best: dict[int, Position] = {}
        prices: dict[int, set[int]] = defaultdict(set)
        for p in self.state.catalog.positions.values():
            if available(p):
                prices[p.family_id].add(p.price)
            current = best.get(p.family_id)
            if current is None or (not available(p), p.price, p.id) < (
                not available(current),
                current.price,
                current.id,
            ):
                best[p.family_id] = p
        return [
            StorefrontOffer(
                p.family_id,
                p.price,
                available(p),
                p.picture_url,
                p.url,
                price_varies=len(prices[p.family_id]) > 1,
            )
            for p in best.values()
        ]

    async def documents(self) -> SearchCatalog:
        content = self.state.catalog.content
        if content is None:
            return SearchCatalog({}, {}, {})
        vendors = {v.slug: v.name for v in content.vendors}
        categories = {
            c.id: SearchCategory(id=c.id, name=c.name, parent_id=c.parent_id)
            for c in content.categories
        }
        families = {}
        by_family: dict[int, list[Position]] = defaultdict(list)
        for position in self.state.catalog.positions.values():
            by_family[position.family_id].append(position)
        for family in content.families:
            positions = by_family[family.id]
            if not positions:
                continue
            first = representative(positions, ())
            popularity, margin = synthetic_signals(family.id)
            enrichment = self.state.enrichments.get(family.id)
            attributes = {v for values in first.attributes.values() for v in values}
            if enrichment:
                attributes.update(enrichment.attributes)
                if enrichment.purpose and enrichment.purpose != categories[family.category_id].name:
                    attributes.add(enrichment.purpose)
            families[family.id] = SearchFamily(
                id=family.id,
                name=family.name,
                vendor=family.vendor,
                vendor_name=vendors[family.vendor],
                category_id=family.category_id,
                category=categories[family.category_id].name,
                product_type=family.product_type,
                description=first.description,
                attributes=sorted(attributes),
                variant_count=len(positions),
                server_edition=any(
                    available(p) and "сервер" in p.name.casefold() for p in positions
                ),
                available_count=sum(available(p) for p in positions),
                popularity=popularity,
                margin=margin,
            )
        terms = {}
        for key, t in self.state.lexicon.terms.items():
            if t.vendor is not None:
                terms[key] = Term(normalized=key, surface=t.text, kind="vendor", target=t.vendor)
            elif t.family is not None:
                terms[key] = Term(
                    normalized=key, surface=t.text, kind="family", target=str(t.family)
                )
            else:
                terms[key] = Term(
                    normalized=key, surface=t.text, kind="category", target=str(t.category)
                )
        return SearchCatalog(families, categories, terms)

    async def variant_inventory(self, family_id: int) -> list[VariantOffer] | None:
        if family_id not in await self.state.catalog.family_ids():
            return None
        return [
            VariantOffer(p.id, p.name, p.price, p.url, p.attributes)
            for p in await self.positions([family_id])
        ]

    async def license_offers(self, ids: Sequence[int]) -> list[LicenseOffer]:
        wanted = set(ids)
        return [
            LicenseOffer(id=p.id, family_id=p.family_id, name=p.name, attributes=p.attributes)
            for p in self.state.catalog.positions.values()
            if p.family_id in wanted and available(p)
        ]

    async def positions(
        self, ids: Sequence[int], *, position_ids: Sequence[int] | None = None
    ) -> list[Position]:
        wanted = set(ids)
        wanted_positions = None if position_ids is None else set(position_ids)
        positions = []
        for p in self.state.catalog.positions.values():
            if p.family_id in wanted and (wanted_positions is None or p.id in wanted_positions):
                row = self.state.enrichments.get(p.family_id)
                derived = row.offers.get(p.id, {}) if row else {}
                positions.append(
                    replace(p, attributes=p.attributes | derived, source_attributes=p.attributes)
                )
        return sorted(
            positions,
            key=lambda p: (p.family_id, p.id),
        )

    async def vectors(self, model: str) -> list[VectorRecord]:
        return [v for v in self.state.catalog.vectors if v.model == model]

    async def rules(self, category_ids: Sequence[int]) -> list[UpsellRule]:
        return [r for r in self.state.upsell.rules if r.category_id in category_ids]

    async def relations(self, family_ids: Sequence[int]) -> list[VendorRelation]:
        return [
            r
            for r in self.state.upsell.relations
            if r.from_family_id in family_ids and r.kind == "compatible"
        ]

    async def promotions(self, category_ids: Sequence[int]) -> list[int]:
        content = self.state.catalog.content
        selected = (
            {f.id for f in content.families if f.category_id in category_ids} if content else set()
        )
        discounts: dict[int, float] = {}
        for position in self.state.catalog.positions.values():
            if (
                position.family_id in selected
                and position.available
                and 0 < position.price < position.old_price
            ):
                discount = (position.old_price - position.price) / position.old_price
                discounts[position.family_id] = max(
                    discounts.get(position.family_id, 0.0), discount
                )
        return sorted(discounts, key=lambda i: (-discounts[i], i))[:4]
