from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from app.domain.errors import ProfileNotFound
from app.domain.search import SearchCatalog
from app.usecase.dto import Customer
from app.usecase.interface.storage import UnitOfWorkFactory
from app.usecase.interface.storefront_offer import StorefrontOffer

type CatalogOrder = Literal["catalog", "price_asc", "price_desc"]


@dataclass(frozen=True, slots=True)
class CatalogCard(StorefrontOffer):
    name: str
    vendor: str
    category: str


@dataclass(frozen=True, slots=True)
class BrowsePage:
    total: int
    items: list[CatalogCard]
    featured: list[CatalogCard]
    personalized: bool


class BrowseCatalog:
    def __init__(
        self, catalog: SearchCatalog, offers: list[StorefrontOffer], customers: list[Customer]
    ) -> None:
        families = catalog.families
        cards = [
            CatalogCard(
                o.family_id,
                o.price_kopecks,
                o.available,
                o.picture_url,
                o.url,
                f.name,
                f.vendor_name,
                f.category,
                price_varies=o.price_varies,
            )
            for o in offers
            if (f := families.get(o.family_id))
        ]
        self.by_family = {card.family_id: card for card in cards}
        cards.sort(key=lambda c: (-families[c.family_id].available_count, c.family_id))
        counts: Counter[str] = Counter()
        vendor_round = {}
        for card in cards:
            vendor_round[card.family_id] = counts[card.vendor]
            counts[card.vendor] += 1
        default = sorted(cards, key=lambda c: (not c.available, vendor_round[c.family_id]))
        self.orders: dict[int | None, dict[CatalogOrder, list[CatalogCard]]] = {
            None: self.sorted_pages(default)
        }
        self.personalized: set[int] = set()
        for customer in customers:
            purchases = [families[i] for i in customer.purchases if i in families]
            vendors = {f.vendor for f in purchases}
            categories = {f.category_id for f in purchases}
            if purchases:
                self.personalized.add(customer.id)
            ranked = sorted(
                default,
                key=lambda c: (
                    not c.available,
                    families[c.family_id].category_id not in categories,
                    families[c.family_id].vendor not in vendors,
                ),
            )
            self.orders[customer.id] = self.sorted_pages(ranked)

    @staticmethod
    def sorted_pages(cards: list[CatalogCard]) -> dict[CatalogOrder, list[CatalogCard]]:
        return {
            "catalog": cards,
            "price_asc": sorted(
                cards, key=lambda c: (not c.available, not c.price_kopecks, c.price_kopecks)
            ),
            "price_desc": sorted(
                cards, key=lambda c: (not c.available, not c.price_kopecks, -c.price_kopecks)
            ),
        }

    @classmethod
    async def load(cls, catalog: SearchCatalog, uow: UnitOfWorkFactory) -> BrowseCatalog:
        async with uow() as tx:
            return cls(
                catalog, await tx.view.storefront_offers(), await tx.customers.demo_profiles()
            )

    def execute(
        self, offset: int, limit: int, order: CatalogOrder, customer_id: int | None = None
    ) -> BrowsePage:
        if customer_id not in self.orders:
            raise ProfileNotFound()
        orders = self.orders[customer_id]
        cards = orders[order]
        featured = orders["catalog"][:8] if customer_id else orders["catalog"][4:12]
        return BrowsePage(
            len(cards),
            cards[offset : offset + limit],
            featured if offset == 0 else [],
            customer_id in self.personalized,
        )
