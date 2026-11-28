from app.domain.journal import Outcome, failure
from app.domain.query_clusters import SearchObservation
from app.usecase.dto import SearchRecord


def search_outcome(record: SearchRecord) -> Outcome:
    groups = record.trace.get("top_four")
    shown = (
        any(group["products"] for group in groups)
        if groups is not None
        else bool(record.shown_family_ids)
    )
    return Outcome(
        record.session_id,
        record.query,
        record.normalized,
        record.available_count,
        record.clicked_family_id is not None,
        record.ordered,
        record.created_at,
        shown,
        record.trace.get("priced_matches"),
        record.trace.get("has_priced_match"),
    )


def observation(row: SearchRecord) -> SearchObservation:
    priced = frozenset(
        p["family_id"]
        for group in row.trace.get("top_four") or []
        for p in group["products"]
        if p.get("role") in ("exact", "replacement")
    )
    clicked = row.clicked_family_id
    return SearchObservation(
        row.id,
        row.session_id,
        row.query,
        row.created_at,
        failure(search_outcome(row)) is True,
        clicked if clicked in priced and row.available_count > 0 else None,
        priced,
    )
