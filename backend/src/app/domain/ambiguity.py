from collections import Counter, defaultdict
from math import log2

from app.domain.catalog_facets import catalog_facets
from app.domain.lexicon import Lexicon
from app.domain.normalization import normalize
from app.domain.search import Hit, Intent, RankedFamily, SearchCatalog


def entropy(weights: list[float]) -> float:
    total = sum(weights)
    if total <= 0:
        return 0.0
    return -sum(w / total * log2(w / total) for w in weights if w > 0)


def clarify(
    intent: Intent,
    hits: list[Hit],
    ranked: list[RankedFamily],
    catalog: SearchCatalog,
    lex: Lexicon,
    excluded: frozenset[int] = frozenset(),
) -> dict[tuple[str, int | None], list[RankedFamily]]:
    words = intent.normalized.split()
    if len(words) != 1 or intent.family_id or intent.vendor or intent.category_id:
        return {}
    token = words[0]
    if len(token) < 3:
        return {}
    facets = catalog_facets(token, hits, catalog, excluded)
    if facets:
        return facets
    groups: dict[str, dict[int, RankedFamily]] = defaultdict(dict)
    ordered_hits = {h.id: h.score for h in hits if h.kind == "family"}
    category_votes: Counter[int] = Counter()
    for category in catalog.categories.values():
        tokens = normalize(category.name).split()
        subject = token in tokens or (
            token == "сервер" and category.name.casefold() == "серверное по"
        )
        if subject and category.id in lex.categories:
            category_votes[category.id] += 1
    for r in ranked:
        f = catalog.families[r.id]
        groups[f.product_type][r.id] = r
    for cid in category_votes:
        for fid in lex.categories[cid]:
            f = catalog.families[fid]
            if fid not in excluded and fid not in groups[f.product_type]:
                score = ordered_hits.get(fid, 0) + 0.01 * f.popularity
                groups[f.product_type][fid] = RankedFamily(
                    id=fid, verdict="substitute", score=score
                )
    viable = {k: v for k, v in groups.items() if len(v) >= 2}
    if len(viable) >= 2 and entropy([min(10, len(v)) for v in viable.values()]) >= 0.75:
        groups_by_type: dict[tuple[str, int | None], list[RankedFamily]] = {}
        for key, members in sorted(viable.items()):
            categories = {catalog.families[fid].category_id for fid in members}
            category_id = next(iter(categories)) if len(categories) == 1 else None
            groups_by_type[key, category_id] = sorted(
                members.values(), key=lambda r: (-r.score, r.id)
            )
        return groups_by_type
    if len(ranked) < 4:
        return {}
    by_cat: dict[int, list[RankedFamily]] = defaultdict(list)
    for r in ranked[:40]:
        by_cat[catalog.families[r.id].category_id].append(r)
    by_cat = {k: v for k, v in by_cat.items() if len(v) >= 4}
    if len(by_cat) >= 2 and entropy([len(v) for v in by_cat.values()]) >= 0.9:
        return {
            ("category", cid): vals
            for cid, vals in sorted(by_cat.items(), key=lambda item: -len(item[1]))[:3]
        }
    return {}
