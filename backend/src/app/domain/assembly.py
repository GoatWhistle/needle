from app.domain.ambiguity import clarify
from app.domain.lexicon import lookup
from app.domain.ranking import candidates
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog


def _group(
    label: str, category: int | None, ranked: list[RankedFamily], catalog: SearchCatalog
) -> ResultGroup:
    selected: list[RankedFamily] = []
    available = 0
    for candidate in ranked:
        selected.append(candidate)
        available += bool(catalog.families[candidate.id].available_count)
        if available >= 4:
            break
    return ResultGroup(
        label=label, category_id=category, families=tuple(selected), shortfall=max(0, 4 - available)
    )


def assemble(intent: Intent, hits: list[Hit], catalog: SearchCatalog) -> PlannedResults:
    lex = lookup(catalog)
    ranked = candidates(intent, hits, catalog, lex)
    groups = clarify(intent, hits, ranked, catalog, lex)
    if groups:
        return PlannedResults(
            ambiguous=True,
            groups=tuple(
                _group(label, category, items, catalog)
                for (label, category), items in groups.items()
            ),
        )
    landing = intent.category_id if intent.family_id is None else None
    return PlannedResults(
        groups=(_group("results", landing, ranked, catalog),),
        first_category=landing,
        category_vendor=intent.vendor if landing else None,
    )
