from collections.abc import Sequence

from app.domain.buyer import Buyer
from app.domain.catalog import attribute_matches, representative
from app.domain.inference import JsonSchema
from app.domain.search import ResultGroup, SearchCatalog
from app.usecase.dto import Customer, Position
from app.usecase.search_results import Product


class BuyerContext:
    def __init__(self, customer: Customer | None, catalog: SearchCatalog) -> None:
        purchases = customer.purchases if customer else ()
        self.buyer = Buyer(
            customer.segment if customer else "smb",
            frozenset(catalog.families[i].vendor for i in purchases if i in catalog.families),
        )
        self.catalog = catalog
        self.offers: list[JsonSchema] = []
        self.order: list[JsonSchema] = []

    def choose(self, positions: Sequence[Position], attrs: Sequence[str]) -> Position:
        family = self.catalog.families.get(positions[0].family_id)
        identity = f"{family.name} {family.vendor_name} {family.vendor}" if family else ""
        prefer_low_price = self.buyer.segment == "smb"
        plain = representative(
            positions, attrs, identity=identity, prefer_low_price=prefer_low_price
        )
        chosen = representative(
            positions,
            attrs,
            identity=identity,
            prefer_low_price=prefer_low_price,
            preference=lambda p: self.buyer.evidence(p.attributes)[0],
        )
        if chosen.id != plain.id:
            self.offers.append(
                {
                    "family_id": chosen.family_id,
                    "previous_position_id": plain.id,
                    "position_id": chosen.id,
                    "matched": self.buyer.evidence(chosen.attributes)[1],
                }
            )
        return chosen

    def order_group(
        self,
        group: ResultGroup,
        products: list[Product],
        attrs: Sequence[str],
        primary_id: int | None,
    ) -> list[Product]:
        scores = {f.id: f.score for f in group.families}
        result = products[:]
        index = 1
        while index < len(products):
            anchor = products[index]
            if anchor.family_id == primary_id:
                index += 1
                continue
            end = index + 1
            while end < len(products):
                p = products[end]
                if (
                    p.family_id == primary_id
                    or p.verdict != anchor.verdict
                    or p.available != anchor.available
                    or abs(scores[p.family_id] - scores[anchor.family_id]) > 0.03
                ):
                    break
                end += 1

            def priority(product: Product) -> tuple[int, int, bool]:
                f = self.catalog.families[product.family_id]
                return (
                    attribute_matches(product.position_name, product.attributes, attrs),
                    self.buyer.evidence(product.attributes)[0],
                    f.vendor in self.buyer.vendors,
                )

            result[index:end] = sorted(products[index:end], key=priority, reverse=True)
            index = end
        if (
            self.buyer.segment == "smb"
            and ("сервер" in attrs or "ноутбук" in attrs)
            and all(p.product_type == "hardware" for p in result)
            and primary_id is None
        ):
            result.sort(key=lambda p: p.price_kopecks)
        if products != result:
            self.order.append(
                {
                    "group": group.label,
                    "before": [p.family_id for p in products],
                    "after": [p.family_id for p in result],
                    "evidence": [
                        {
                            "family_id": p.family_id,
                            "matched": self.buyer.evidence(p.attributes)[1],
                            "purchased_vendor": p.vendor_slug in self.buyer.vendors,
                        }
                        for p in result
                    ],
                }
            )
        return result
