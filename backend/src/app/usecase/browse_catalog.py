from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Literal

from app.domain.search import SearchCatalog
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


class BrowseCatalog:
    def __init__(self, catalog: SearchCatalog, offers: list[StorefrontOffer]) -> None:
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
            )
            for o in offers
            if (f := families.get(o.family_id))
        ]
        cards.sort(key=lambda c: (-families[c.family_id].available_count, c.family_id))
        counts: Counter[str] = Counter()
        vendor_round = {}
        for card in cards:
            vendor_round[card.family_id] = counts[card.vendor]
            counts[card.vendor] += 1
        self.pages: dict[CatalogOrder, list[CatalogCard]] = {
            "catalog": sorted(cards, key=lambda c: (not c.available, vendor_round[c.family_id])),
            "price_asc": sorted(
                cards,
                key=lambda c: (not c.available, not c.price_kopecks, c.price_kopecks, c.family_id),
            ),
            "price_desc": sorted(
                cards,
                key=lambda c: (not c.available, not c.price_kopecks, -c.price_kopecks, c.family_id),
            ),
        }

    @classmethod
    async def load(cls, catalog: SearchCatalog, uow: UnitOfWorkFactory) -> BrowseCatalog:
        async with uow() as tx:
            return cls(catalog, await tx.view.storefront_offers())

    def execute(self, offset: int, limit: int, order: CatalogOrder) -> BrowsePage:
        cards = self.pages[order]
        return BrowsePage(len(cards), cards[offset : offset + limit])
