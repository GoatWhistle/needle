from dataclasses import dataclass

from app.domain.category_intent import capable_families
from app.domain.normalization import is_known_cyrillic_word
from app.domain.product_tasks import product_task
from app.domain.search import Intent, SearchCatalog


@dataclass(frozen=True, slots=True)
class OfferFit:
    family_id: int
    position_id: int
    priced: bool
    verified: bool
    mismatch: bool
    main_role: bool


@dataclass(frozen=True, slots=True)
class ResultQuality:
    visible: int
    priced_matches: int
    scope_conflict: bool
    blocked_edit_unresolved: bool
    all_planned_unavailable: bool
    eligible: bool
    reasons: tuple[str, ...]
    supported_first: bool
    verified_ids: tuple[int, ...]
    mismatches: frozenset[int]

    @property
    def score(self) -> tuple[bool, int]:
        return self.supported_first, min(4, self.priced_matches)


def _within(category: int, target: int, catalog: SearchCatalog) -> bool:
    visited = set()
    while category not in visited:
        if category == target:
            return True
        visited.add(category)
        item = catalog.categories.get(category)
        if item is None or item.parent_id is None:
            break
        category = item.parent_id
    return False


def assess_quality(
    intent: Intent,
    catalog: SearchCatalog,
    offers: tuple[OfferFit, ...],
    scopes: tuple[str, ...],
    dual_channel: frozenset[int],
    *,
    all_unavailable: bool = False,
    enabled: bool = True,
) -> ResultQuality:
    allowed = {
        fid
        for match in intent.scopes
        for fid in capable_families(match, catalog, replacement=intent.explicit_replacement)
    }
    reviewed = {c.family_id for s in catalog.scopes if s.id in scopes for c in s.capabilities}
    has_target = bool(
        intent.scopes
        or intent.task
        or intent.category_id is not None
        or intent.family_id is not None
        or intent.vendor
    )

    def supported(fid: int) -> bool:
        family = catalog.families.get(fid)
        if family is None:
            return False
        if intent.vendor and (family.vendor == intent.vendor) == intent.explicit_replacement:
            return False
        if (
            intent.family_id is not None
            and (fid == intent.family_id) == intent.explicit_replacement
        ):
            return False
        if intent.scopes and fid not in allowed:
            return False
        if intent.category_id is not None and not _within(
            family.category_id, intent.category_id, catalog
        ):
            return False
        if intent.task and not intent.scopes and product_task(family) != intent.task:
            return False
        return has_target or fid in dual_channel and fid in reviewed

    lead = offers[0] if offers else None
    scoped_lead = bool(lead and supported(lead.family_id) and lead.main_role)
    conflict = bool(lead and has_target and not scoped_lead)
    blocked = any(
        not e.accepted or any(is_known_cyrillic_word(w) for w in e.original.split())
        for e in intent.correction_decisions
    )
    anchored = bool(lead and (scoped_lead or lead.family_id in dual_channel))
    unresolved = blocked and not (intent.scopes or anchored)
    matched = tuple(
        dict.fromkeys(
            o.family_id
            for o in offers
            if o.priced and o.verified and o.main_role and supported(o.family_id)
        )
    )
    reasons: list[str] = []
    if not offers:
        reasons.append("empty")
    if conflict:
        reasons.append("scope_conflict")
        if (
            lead
            and intent.vendor
            and (family := catalog.families.get(lead.family_id))
            and (family.vendor == intent.vendor) == intent.explicit_replacement
        ):
            reasons.append("wrong_supplier")
    if unresolved:
        reasons.append("blocked_edit_unresolved")
    trigger = bool(reasons)
    if lead and not lead.verified:
        reasons.append("unsupported_sku")
    if not enabled:
        reasons.append("disabled")
    if intent.constraints.explicit:
        reasons.append("explicit_constraints")
    if all_unavailable:
        reasons.append("all_planned_unavailable")
    if not scopes:
        reasons.append("no_reviewed_scope")
    if len(intent.scopes) > 1:
        reasons.append("ambiguous_task")
    eligible = (
        trigger
        and enabled
        and not intent.constraints.explicit
        and not all_unavailable
        and bool(scopes)
        and len(intent.scopes) <= 1
    )
    return ResultQuality(
        len(offers),
        len(matched),
        conflict,
        unresolved,
        all_unavailable,
        eligible,
        tuple(reasons or ["supported_lead" if scoped_lead else "no_trigger"]),
        bool(lead and scoped_lead and lead.verified),
        matched,
        frozenset(
            o.position_id
            for o in offers
            if o.mismatch or (has_target and o.main_role and not supported(o.family_id))
        ),
    )
