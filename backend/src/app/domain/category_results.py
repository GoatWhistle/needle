from dataclasses import replace

from app.domain.category_intent import capable_families
from app.domain.category_scope import ScopeMatch
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog
from app.domain.supplier_selection import ranked_group


def category_results(intent: Intent, hits: list[Hit], catalog: SearchCatalog) -> PlannedResults:
    scores = {h.id: h.score for h in hits if h.kind == "family"}
    groups: list[ResultGroup] = []
    for match in intent.scopes:
        ids = capable_families(match, catalog, replacement=intent.explicit_replacement)
        if match.line is not None:
            groups.append(line_results(intent, match, ids, scores, catalog))
            continue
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
        label = match.id if len(intent.scopes) > 1 or intent.dictionary_form else "results"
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


def line_results(
    intent: Intent,
    match: ScopeMatch,
    ids: tuple[int, ...],
    scores: dict[int, float],
    catalog: SearchCatalog,
) -> ResultGroup:
    line = match.line
    assert line is not None
    preferred = intent.family_id or next(iter(line.family_ids), None)
    ranked = [
        RankedFamily(
            id=fid,
            verdict="exact" if fid in line.family_ids else "substitute",
            score=scores.get(fid, 0.0),
        )
        for fid in ids
    ]
    ranked.sort(
        key=lambda r: (
            r.verdict != "exact",
            r.id != preferred,
            -r.score,
            -catalog.families[r.id].popularity,
            r.id,
        )
    )
    stocked = [r for r in ranked if catalog.families[r.id].available_count]
    unpriced = tuple(r for r in ranked if not catalog.families[r.id].available_count)[:4]
    owner = catalog.families[line.family_ids[0]].vendor if line.family_ids else None
    group = ranked_group(
        stocked, catalog, owner, label=match.id, fallback=unpriced, fill_same_supplier=True
    )
    return replace(group, unpriced=unpriced)
