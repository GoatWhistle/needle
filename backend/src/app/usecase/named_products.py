from app.domain.catalog_identity import catalog_key
from app.domain.lexicon import lookup
from app.usecase.buyer_context import BuyerContext
from app.usecase.interface.catalog_view import CatalogView
from app.usecase.merchandising import Merchandising
from app.usecase.search_results import Group


def _forms(word: str) -> set[str]:
    if not any(char.isdigit() for char in word):
        return {word}
    return {word, word.translate(_TO_CYRILLIC), word.translate(_TO_LATIN)}


_TO_CYRILLIC = str.maketrans("caeopxk", "саеорхк")
_TO_LATIN = str.maketrans("саеорхк", "caeopxk")


async def named_products(
    display: Merchandising,
    view: CatalogView,
    query: str,
    attributes: tuple[str, ...],
    buyer: BuyerContext,
) -> Group | None:
    catalog = display.catalog
    lex = lookup(catalog)
    words = list(dict.fromkeys(catalog_key(query).split()))
    matches = [
        set().union(*(lex.words.get(form, set()) for form in _forms(word))) for word in words
    ]
    if not matches or not all(matches):
        return None
    ids = set.intersection(*matches)
    stocked = sorted(
        (fid for fid in ids if catalog.families[fid].available_count),
        key=lambda fid: (-catalog.families[fid].available_count, fid),
    )[:4]
    if not stocked:
        return None
    found = await display.products(view, stocked, attributes, buyer=buyer)
    cards = [found[fid] for fid in stocked if fid in found and found[fid].available]
    if not cards:
        return None
    return Group(label="named", category_id=None, products=cards, shortfall=4 - len(cards))
