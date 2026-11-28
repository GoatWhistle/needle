from app.domain.category_intent import capable_families
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog
from app.domain.supplier_selection import ranked_group


def category_results(intent: Intent, hits: list[Hit], catalog: SearchCatalog) -> PlannedResults:
    scores = {h.id: h.score for h in hits if h.kind == "family"}
    groups: list[ResultGroup] = []
    for match in intent.scopes:
        ids = capable_families(match, catalog, replacement=intent.explicit_replacement)
        ranked = [
            RankedFamily(
                id=i,
                verdict="substitute" if intent.explicit_replacement else "exact",
                score=scores.get(i, 0.0),
            )
            for i in ids
        ]
        ranked.sort(
            key=lambda r: (
                r.id != intent.family_id,
                -r.score,
                -catalog.families[r.id].popularity,
                -catalog.families[r.id].margin,
                r.id,
            )
        )
        stocked = [r for r in ranked if catalog.families[r.id].available_count]
        label = match.id if len(intent.scopes) > 1 else "results"
        if match.missing_name:
            label = "requested_name_absent"
        elif not stocked:
            label = "scope_unavailable"
        groups.append(ranked_group(stocked, catalog, match.vendor, label=label, fallback=ranked))
    return PlannedResults(
        groups=tuple(groups),
        purpose_scoped=True,
        ambiguous=len(groups) > 1,
        requested_family_id=intent.family_id,
        explicit_replacement=intent.explicit_replacement,
    )
