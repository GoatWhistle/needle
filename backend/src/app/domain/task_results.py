from app.domain.lexicon import Lexicon
from app.domain.product_tasks import product_task, task_fit
from app.domain.ranking import candidates
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog
from app.domain.substitution import addon_mismatch, same_photo_editing_task
from app.domain.supplier_selection import named_supplier, select_suppliers


def task_results(
    intent: Intent, hits: list[Hit], catalog: SearchCatalog, lex: Lexicon
) -> PlannedResults | None:
    source = catalog.families.get(intent.family_id) if intent.family_id is not None else None
    task = product_task(source) if source else intent.task
    named_unavailable = bool(source and not source.available_count)
    if not intent.explicit_replacement and not named_unavailable and intent.task is None:
        return None
    if task:
        retrieved = {hit.id: hit.score for hit in hits if hit.kind == "family"}
        ranked = [
            RankedFamily(
                id=f.id,
                verdict="exact"
                if intent.task and not intent.explicit_replacement
                else "substitute",
                score=task_fit(task, f, intent.normalized)
                + retrieved.get(f.id, 0) * 3
                + f.popularity * 0.01,
            )
            for f in catalog.families.values()
            if f.available_count
            and (
                product_task(f) == task
                or (
                    task == "photos"
                    and source is not None
                    and not addon_mismatch(source, f)
                    and same_photo_editing_task(source, f)
                )
            )
        ]
    else:
        ranked = candidates(intent, hits, catalog, lex)
    excluded_vendor = intent.vendor if intent.explicit_replacement else None
    scored = (
        r
        for r in ranked
        if catalog.families[r.id].available_count
        and (excluded_vendor is None or catalog.families[r.id].vendor != excluded_vendor)
        and r.verdict != "alternative"
    )
    top = select_suppliers(
        sorted(scored, key=lambda r: (-r.score, r.id)), catalog, named_supplier(intent, lex)
    )
    return PlannedResults(
        groups=(ResultGroup(label="results", families=top, shortfall=4 - len(top)),),
        requested_family_id=source.id if source else None,
        explicit_replacement=intent.explicit_replacement,
    )
