from dataclasses import replace

from app.domain.catalog_identity import catalog_key
from app.domain.catalog_phrase import named_catalog_phrase
from app.domain.category_intent import resolve_category_intent
from app.domain.intent_terms import infer_terms
from app.domain.jargon_intent import jargon_intent
from app.domain.normalization import normalize
from app.domain.platform_intent import split_linux_condition
from app.domain.product_tasks import replacement_subject
from app.domain.search import Intent, SearchCatalog


def infer(query: str, catalog: SearchCatalog) -> Intent:
    condition = split_linux_condition(query)
    if condition:
        subject, platform, explicit = condition
        subject_intent = infer(subject, catalog)
        clear_subject = (
            subject_intent.dictionary_form
            or subject_intent.scopes
            or subject_intent.family_id is not None
        )
        category_shorthand = subject_intent.dictionary_form and any(
            match.line is None for match in subject_intent.scopes
        )
        if clear_subject and (explicit or category_shorthand):
            reading = (
                catalog_key(subject)
                if subject_intent.dictionary_form
                else subject_intent.normalized
            )
            return replace(
                subject_intent,
                normalized=f"{reading} {platform}",
                platform=platform,
            )
    base = infer_terms(query, catalog)
    if not catalog.scopes:
        return base
    raw = catalog_key(query)
    replacement = (
        replacement_subject(raw) is not None or replacement_subject(normalize(raw)) is not None
    )
    family_id, vendor = named_catalog_phrase(query, catalog, decisions=base.correction_decisions)
    matches = resolve_category_intent(
        query, base.normalized, catalog, source=family_id, vendor=vendor, replacement=replacement
    )
    directed = jargon_intent(
        raw,
        base,
        catalog,
        family_id=family_id,
        vendor=vendor,
        matches=matches,
        replacement=replacement,
    )
    if directed is not None:
        return directed
    if family_id is not None and not replacement:
        family = catalog.families[family_id]
        return replace(
            base,
            family_id=family_id,
            vendor=family.vendor,
            category_id=family.category_id,
            task=None,
            confidence=0.98,
        )
    if matches:
        return replace(
            base,
            scopes=matches,
            family_id=family_id,
            vendor=vendor,
            category_id=None,
            explicit_replacement=replacement,
            confidence=0.9 if len(matches) == 1 else 0.6,
        )
    if family_id is not None:
        family = catalog.families[family_id]
        return replace(
            base,
            family_id=family_id,
            vendor=family.vendor,
            category_id=family.category_id,
            explicit_replacement=replacement,
            confidence=0.98,
        )
    if (
        vendor is not None
        and base.family_id is None
        and not any(w.isdecimal() for w in raw.split())
    ):
        return replace(base, vendor=vendor)
    return base
