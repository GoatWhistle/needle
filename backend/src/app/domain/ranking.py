from collections import Counter
from math import log1p
from typing import Literal

from app.domain.lexicon import Lexicon
from app.domain.normalization import normalize
from app.domain.replacement_scope import replacement_scope
from app.domain.search import Hit, Intent, RankedFamily, SearchCatalog, SearchFamily
from app.domain.substitution import (
    SCAN_WORDS,
    addon_mismatch,
    image_editing_category,
    network_scanner,
    same_product_line,
    same_task,
)

_GENERIC = {"программа", "программный", "обеспечение", "решение", "другой", "работа", "по", "и"}


def _siblings(category_id: int, catalog: SearchCatalog, lex: Lexicon) -> set[int]:
    category = catalog.categories.get(category_id)
    parent = catalog.categories.get(category.parent_id) if category and category.parent_id else None
    if not category or not parent:
        return set()
    topic = set(normalize(category.name).split()) & set(normalize(parent.name).split()) - _GENERIC
    if not topic:
        return set()
    return lex.categories.get(parent.id, set()) - lex.categories.get(category_id, set())


def _retrieved_relevance(
    words: set[str], name: tuple[str, ...], family: SearchFamily, hit: Hit | None
) -> Literal["exact", "substitute"] | None:
    if not words:
        return None
    if words.issubset(name):
        return "exact"
    if not hit:
        return None
    evidence = set(normalize(family.category + " " + family.description).split()) | set(name)
    if words.issubset(evidence):
        return "exact"
    semantic = hit.semantic or 0.0
    lexical = hit.lexical or 0.0
    if len(words) >= 2 and (
        semantic >= 0.68
        or (semantic >= 0.54 and lexical > 0 and len(words & evidence) * 2 >= len(words))
    ):
        return "substitute"
    return None


def candidates(
    intent: Intent, hits: list[Hit], catalog: SearchCatalog, lex: Lexicon
) -> list[RankedFamily]:
    scope = replacement_scope(intent, lex, catalog)
    if scope:
        intent = scope
    retrieved = {hit.id: hit for hit in hits if hit.kind == "family"}
    words = set(intent.normalized.split())
    category_ids = lex.categories.get(intent.category_id, set()) if intent.category_id else set()
    primary = catalog.families.get(intent.family_id) if intent.family_id is not None else None
    related = _siblings(primary.category_id, catalog, lex) if primary else set()
    task_ids: set[int] = set()
    if primary and network_scanner(primary.name):
        for word in SCAN_WORDS:
            task_ids.update(lex.words.get(word, ()))
    if primary and image_editing_category(primary.category):
        for category in catalog.categories.values():
            if image_editing_category(category.name):
                task_ids.update(lex.categories.get(category.id, ()))
    vendor_ids = {f.id for f in catalog.families.values() if f.vendor == intent.vendor}
    brand_query = (
        intent.vendor is not None
        and not primary
        and intent.category_id is None
        and not scope
        and lex.suppliers.get(intent.normalized) == intent.vendor
    )
    line_counts = (
        Counter(
            catalog.families[fid].category_id
            for fid in vendor_ids
            if catalog.families[fid].available_count
        )
        if (scope and scope.vendor and not primary and not scope.category_id) or brand_query
        else Counter[int]()
    )
    functional_words = words - _GENERIC
    if primary:
        functional_words &= set(lex.names[primary.id])
        functional_words -= set(normalize(primary.vendor_name + " " + primary.vendor).split())
        functional_words -= {
            "edition",
            "special",
            "pro",
            "professional",
            "enterprise",
            "для",
            "for",
        }
        functional_words = {w for w in functional_words if not w.isdigit()}
    os_names = {"ос", "os", "linux", "windows", "unix"}
    server_words = {"server", "сервер"}
    server_primary = primary is not None and bool(server_words.intersection(lex.names[primary.id]))
    ids = set(retrieved) | category_ids | related | task_ids | vendor_ids
    for word in words:
        ids.update(lex.words.get(word, ()))
    ranked: list[RankedFamily] = []
    for fid in ids:
        f = catalog.families.get(fid)
        if f is None:
            continue
        name = lex.names[fid]
        overlap = words.intersection(name)
        same_vendor = fid in vendor_ids
        same_category = fid in category_ids
        if primary and fid == primary.id:
            ranked.append(
                RankedFamily(id=fid, verdict="substitute" if scope else "exact", score=100.0)
            )
            continue
        hit = retrieved.get(fid)
        tier: Literal["exact", "substitute", "alternative"]
        if primary:
            shared_task = (same_category or fid in related or fid in task_ids) and same_task(
                primary, f
            )
            if not same_category and fid not in related and not shared_task:
                continue
            shared_name = functional_words.intersection(name)
            os_replacement = (
                "операционный система" in normalize(primary.category)
                and "операционный система" in normalize(f.category)
                and bool(os_names.intersection(lex.names[primary.id]))
                and bool(os_names.intersection(name))
            )
            if primary.product_type != f.product_type or addon_mismatch(primary, f):
                continue
            if server_primary and not (f.server_edition or server_words.intersection(name)):
                continue
            if not (
                shared_name
                or os_replacement
                or shared_task
                or same_product_line(primary, f, lex.names[primary.id], name)
            ):
                continue
            tier = "substitute"
        elif intent.category_id is not None:
            if not same_category:
                continue
            tier = "exact" if not scope and (same_vendor or not intent.vendor) else "substitute"
        elif intent.vendor:
            if not same_vendor:
                continue
            tier = "substitute" if scope else "exact"
        else:
            relevance = _retrieved_relevance(words, name, f, hit)
            if relevance is None:
                continue
            tier = relevance
        score = (
            len(overlap) / max(1, len(words)) * 4
            + len(overlap) / max(1, len(name))
            + (hit.score * 12 if hit else 0)
            + same_category * 0.5
            + line_counts[f.category_id] / max(1, len(vendor_ids)) * 4
            + f.popularity * 0.02
            + f.margin * 0.01
            + brand_query * log1p(min(f.available_count, 80))
        )
        ranked.append(RankedFamily(id=fid, verdict=tier, score=score))
    tiers = {"exact": 0, "substitute": 1, "alternative": 2}
    return sorted(ranked, key=lambda r: (tiers[r.verdict], -r.score, r.id))
