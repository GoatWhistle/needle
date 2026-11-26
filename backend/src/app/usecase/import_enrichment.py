from collections.abc import Sequence
from itertools import batched

from app.usecase.enrich_families import ExtractCompatibility, aliases_for, offer_facts
from app.usecase.interface.enrichment import Enrichment
from app.usecase.interface.storage import UnitOfWorkFactory


class ImportEnrichment:
    def __init__(self, uow: UnitOfWorkFactory, extract: ExtractCompatibility) -> None:
        self.uow = uow
        self.extract = extract

    async def execute(self, rows: Sequence[Enrichment], digest: str, catalog_digest: str) -> bool:
        async with self.uow() as tx:
            if await tx.catalog.reserve("catalog", catalog_digest):
                raise ValueError("Install the catalog before enrichment")
            if not await tx.catalog.reserve("enrichment", digest):
                return False
            catalog = await tx.view.documents()
            if sorted(r.family_id for r in rows) != sorted(catalog.families):
                raise ValueError("Snapshot must cover each catalog family exactly once")
            existing = {r.family_id: r for r in await tx.enrichment.rows()}
            for batch in batched(rows, 100):
                references = sorted(
                    {r.source_position for r in batch} | {i for r in batch for i in r.offers}
                )
                offers = {p.id: p for p in await tx.enrichment.raw_offers(references)}
                for r in batch:
                    if any(
                        i not in offers or offers[i].family_id != r.family_id
                        for i in (r.source_position, *r.offers)
                    ):
                        raise ValueError("Snapshot references a position outside its family")
                    if any(
                        offer_facts(offers[i], self.extract) != values
                        for i, values in r.offers.items()
                    ):
                        raise ValueError("Snapshot offer compatibility differs from source")
                    if r.family_id in existing and existing[r.family_id] != r:
                        raise ValueError("Snapshot differs from installed family enrichment")
                await tx.enrichment.save(batch)
            await tx.enrichment.publish_aliases(aliases_for(catalog, rows))
            await tx.commit()
        return True
