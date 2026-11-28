from collections import defaultdict
from collections.abc import Iterator, Sequence
from random import Random

from app.domain.catalog_identity import catalog_key
from app.usecase.dto import Catalog, Customer, Synonym, UpsellRule, VendorRelation
from app.usecase.interface.storage import Feed, UnitOfWorkFactory


def catalog_terms(catalog: Catalog) -> Iterator[Synonym]:
    terms: dict[str, set[Synonym]] = defaultdict(set)
    for vendor in catalog.vendors:
        for text in (vendor.name, vendor.slug):
            key = catalog_key(text)
            terms[key].add(Synonym(text=text, normalized=key, vendor=vendor.slug))
    for category in catalog.categories:
        key = catalog_key(category.name)
        terms[key].add(Synonym(text=category.name, normalized=key, category=category.id))
    for family in catalog.families:
        key = catalog_key(family.name)
        terms[key].add(Synonym(text=family.name, normalized=key, family=family.id))
    for key, choices in terms.items():
        if not key:
            continue
        targets = {(c.vendor, c.category, c.family) for c in choices}
        categories = [c for c in choices if c.category is not None]
        if len(targets) == 1:
            yield min(choices, key=lambda c: c.text)
        elif len(categories) == 1:
            yield categories[0]


def profiles(catalog: Catalog) -> Iterator[Customer]:
    generator = Random(1729)
    families = sorted(f.id for f in catalog.families)
    segments = ("smb", "corporate", "government", "individual")
    for i in range(16):
        yield Customer(
            id=i + 1,
            name=f"Демо {i + 1:02d}",
            segment=segments[i % len(segments)],
            purchases=tuple(generator.sample(families, min(len(families), 1 + i % 3))),
            synthetic=True,
        )


class ImportCatalog:
    def __init__(self, uow: UnitOfWorkFactory, feed: Feed) -> None:
        self.uow = uow
        self.feed = feed

    async def execute(
        self,
        *,
        expected_digest: str,
        rules: Sequence[UpsellRule],
        relations: Sequence[VendorRelation] = (),
    ) -> bool:
        if self.feed.digest() != expected_digest:
            raise ValueError("Catalog feed checksum mismatch")
        async with self.uow() as tx:
            imported = await tx.catalog.reserve("catalog", expected_digest)
            if imported:
                catalog = self.feed.catalog()
                await tx.catalog.save_catalog(catalog)
                await tx.catalog.add_positions(self.feed.positions(catalog))
                await tx.lexicon.add_catalog_terms(catalog_terms(catalog))
                await tx.customers.save(profiles(catalog))
            await tx.upsell.save(rules)
            await tx.upsell.save_relations(relations)
            await tx.commit()
        return imported
