from typing import Literal

from app.domain.lexicon import Lexicon
from app.domain.search import Hit, Intent, RankedFamily, SearchCatalog


def candidates(
    intent: Intent, hits: list[Hit], catalog: SearchCatalog, lex: Lexicon
) -> list[RankedFamily]:
    weights = {hit.id: hit.score for hit in hits if hit.kind == "family"}
    words = set(intent.normalized.split())
    category_ids = lex.categories.get(intent.category_id, set()) if intent.category_id else set()
    primary = catalog.families.get(intent.family_id) if intent.family_id is not None else None
    ids = set(weights) | category_ids
    if primary:
        ids.add(primary.id)
    if intent.vendor:
        ids.update(f.id for f in catalog.families.values() if f.vendor == intent.vendor)
    for word in words:
        ids.update(lex.words.get(word, ()))
    ranked: list[RankedFamily] = []
    for fid in ids:
        f = catalog.families.get(fid)
        if f is None:
            continue
        name = lex.names[fid]
        overlap = words.intersection(name)
        same_vendor = intent.vendor is not None and intent.vendor == f.vendor
        same_category = fid in category_ids
        if primary and fid == primary.id:
            verdict = RankedFamily(id=fid, verdict="exact", score=100.0)
            ranked.append(verdict)
            continue
        if not f.available_count:
            continue
        score = (
            len(overlap) / max(1, len(words)) * 4
            + len(overlap) / max(1, len(name))
            + weights.get(fid, 0) * 12
            + f.popularity * 0.02
            + f.margin * 0.01
        )
        tier: Literal["exact", "substitute", "alternative"]
        if primary:
            if not same_category:
                continue
            tier = "substitute" if same_vendor or overlap else "alternative"
        elif intent.category_id is not None:
            if not same_category:
                continue
            tier = "exact" if same_vendor or not intent.vendor else "alternative"
        elif intent.vendor:
            if not same_vendor:
                continue
            tier = "exact"
        else:
            meaningful = {w for w in words if len(w) >= 2}
            if not meaningful or not meaningful.issubset(name):
                continue
            tier = "exact"
        ranked.append(RankedFamily(id=fid, verdict=tier, score=score))
    tiers = {"exact": 0, "substitute": 1, "alternative": 2}
    return sorted(ranked, key=lambda r: (tiers[r.verdict], -r.score, r.id))
