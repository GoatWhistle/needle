from collections import defaultdict

from app.domain.search import SearchCatalog, TargetKind, Term

type DocumentKey = tuple[TargetKind, str]


def term_key(term: Term) -> DocumentKey:
    target = term.target.casefold() if term.kind == "vendor" else term.target
    return term.kind, target


def family_keys(catalog: SearchCatalog) -> dict[DocumentKey, tuple[int, ...]]:
    by_key: dict[DocumentKey, list[int]] = defaultdict(list)
    for family in catalog.families.values():
        by_key["family", str(family.id)].append(family.id)
        by_key["vendor", family.vendor.casefold()].append(family.id)
        seen = set()
        category = catalog.categories.get(family.category_id)
        while category is not None and category.id not in seen:
            by_key["category", str(category.id)].append(family.id)
            seen.add(category.id)
            category = (
                catalog.categories.get(category.parent_id)
                if category.parent_id is not None
                else None
            )
        if not seen:
            by_key["category", str(family.category_id)].append(family.id)
    return {key: tuple(ids) for key, ids in by_key.items()}
