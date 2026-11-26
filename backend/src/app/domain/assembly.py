from app.domain.ambiguity import clarify
from app.domain.lexicon import lookup
from app.domain.ranking import candidates
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog


def _group(
    label: str, category: int | None, ranked: list[RankedFamily], catalog: SearchCatalog
) -> ResultGroup:
    relevant = {r.id: r for r in ranked if r.verdict != "alternative"}
    ordered = sorted(relevant.values(), key=lambda r: (r.verdict != "exact", -r.score, r.id))
    priced = [r for r in ordered if catalog.families[r.id].available_count][:4]
    fallback = [r for r in ordered if not catalog.families[r.id].available_count][:4]
    return ResultGroup(
        label=label,
        category_id=category,
        families=tuple(priced or fallback),
        shortfall=4 - len(priced),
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
