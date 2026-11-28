from collections.abc import Awaitable, Callable, Sequence

from app.usecase.interface.catalog_view import CatalogView
from app.usecase.search_results import Block, Product, RelationEvidence

type CardLoader = Callable[[CatalogView, Sequence[int], Sequence[str]], Awaitable[dict[int, Product]]]


async def vendor_verified(
    cards: CardLoader, view: CatalogView, leads: Sequence[Product], shown: set[int]
) -> list[Block]:
    relations = [
        r for r in await view.relations([p.family_id for p in leads]) if r.to_family_id not in shown
    ]
    if not relations:
        return []
    targets = list(dict.fromkeys(r.to_family_id for r in relations))
    found = await cards(view, targets, ())
    products = [found[fid] for fid in targets if fid in found and found[fid].available]
    if not products:
        return []
    shown.update(p.family_id for p in products)
    listed = {p.family_id for p in products}
    evidence = tuple(
        RelationEvidence(
            family_id=r.to_family_id,
            source_url=r.source_url,
            source_title=r.source_title,
            source_quote=r.source_quote,
        )
        for r in relations
        if r.to_family_id in listed
    )
    return [Block(kind="vendor_verified", reason="", products=products, evidence=evidence)]
