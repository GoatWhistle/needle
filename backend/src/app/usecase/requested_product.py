from dataclasses import replace

from app.domain.license_constraints import purchase_fact
from app.domain.search import PlannedResults
from app.usecase.interface.catalog_view import CatalogView
from app.usecase.search_results import Block, Group, Product


def without_family(blocks: list[Block], family_id: int) -> list[Block]:
    result = []
    for block in blocks:
        other = [p for p in block.products if p.family_id != family_id]
        if other:
            result.append(replace(block, products=other))
    return result


async def place_requested(
    view: CatalogView,
    planned: PlannedResults,
    primary: Product | None,
    filled: list[Group],
    blocks: list[Block],
) -> tuple[list[Group], list[Block]]:
    if primary and primary.family_id == planned.requested_family_id:
        requested = replace(primary, role="requested")
        if planned.explicit_replacement:
            blocks.append(Block(kind="requested", reason="", products=[requested]))
        elif filled and primary.family_id not in {
            p.family_id for g in filled for p in g.products if p.role == "exact"
        }:
            offers = await view.license_offers([primary.family_id])
            renewal_only = bool(offers) and all(
                purchase_fact(p.name, p.attributes)[0] == "renewal" for p in offers
            )
            requested = replace(requested, available=False, renewal_only=renewal_only)
            blocks = without_family(blocks, primary.family_id)

            alternatives = [p for p in filled[0].products if p.family_id != primary.family_id]
            filled[0] = replace(filled[0], products=[requested, *alternatives])
    return filled, blocks
