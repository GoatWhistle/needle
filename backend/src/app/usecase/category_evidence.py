from dataclasses import asdict, dataclass
from typing import Literal

from app.domain.category_intent import capable_families, nominated_scopes
from app.domain.normalization import layout, normalize
from app.domain.search import Hit, Intent, SearchCatalog
from app.usecase.online_search import Trace


@dataclass(frozen=True, slots=True)
class SearchAbsence:
    kind: Literal["absent", "unavailable"]
    reason: str
    scope: str
    name: str | None = None


def scope_absence(
    intent: Intent, available_count: int, *, has_exact: bool = False
) -> SearchAbsence | None:
    if len(intent.scopes) != 1:
        return None
    match = intent.scopes[0]
    if match.line:
        if not match.line.family_ids:
            return SearchAbsence("absent", "named_product_not_offered", match.id, match.line.name)
        if not has_exact and not intent.explicit_replacement:
            return SearchAbsence(
                "unavailable", "no_verified_offer_for_line", match.id, match.line.name
            )
    if available_count:
        return None
    if match.missing_name:
        return SearchAbsence("absent", "named_product_outside_scope", match.id, match.missing_name)
    return SearchAbsence("unavailable", "no_verified_offer_in_scope", match.id)


def trace_scope(intent: Intent, hits: list[Hit], catalog: SearchCatalog, trace: Trace) -> None:
    if not catalog.scopes:
        return
    ids = tuple(h.id for h in hits if h.kind == "family")
    choices = []
    for match in intent.scopes:
        eligible = capable_families(match, catalog, replacement=intent.explicit_replacement)
        choices.append(
            {
                **asdict(match),
                "eligible_count": len(eligible),
                "retrieved_count": len(set(ids).intersection(eligible)),
                "injected_count": len(set(eligible).difference(ids)),
                "scope_excluded": len(set(ids).difference(eligible)),
            }
        )
    trace("category_scope", matches=choices, nominated=nominated_scopes(ids, catalog))


def suggestion_ids(
    prefix: str, intent: Intent, catalog: SearchCatalog, ids: list[int]
) -> list[int]:
    if len(intent.scopes) == 1:
        if line := intent.scopes[0].line:
            return [fid for fid in line.family_ids if catalog.families[fid].available_count]
        ids = [
            i
            for i in capable_families(intent.scopes[0], catalog)
            if catalog.families[i].available_count
        ]
    resolved = intent.family_id
    complete = intent.normalized in {normalize(prefix), normalize(layout(prefix))}
    if resolved is not None and (resolved in ids or complete):
        return [resolved, *(i for i in ids if i != resolved)]
    return ids
