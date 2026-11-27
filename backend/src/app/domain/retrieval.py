from collections import defaultdict
from collections.abc import Sequence
from typing import Literal

from app.domain.search import Hit, PlannedResults, RankedFamily, ResultGroup, SearchCatalog


def reciprocal_rank(lexical: Sequence[Hit], semantic: Sequence[Hit]) -> list[Hit]:
    scores: dict[tuple[Literal["family", "category"], int], float] = defaultdict(float)
    lexical_scores = {(h.kind, h.id): h.score for h in lexical}
    semantic_scores = {(h.kind, h.id): h.score for h in semantic}
    for listing in (lexical, semantic):
        for rank, hit in enumerate(listing, start=1):
            scores[hit.kind, hit.id] += 1 / (60 + rank)
    return [
        Hit(
            kind=kind,
            id=id_,
            score=score,
            lexical=lexical_scores.get((kind, id_)),
            semantic=semantic_scores.get((kind, id_)),
        )
        for (kind, id_), score in sorted(scores.items(), key=lambda entry: (-entry[1], entry[0]))
    ]


def baseline_results(hits: Sequence[Hit], catalog: SearchCatalog) -> PlannedResults:
    first = [h for h in hits if h.kind == "family"][:4]
    families = tuple(RankedFamily(id=h.id, verdict="exact", score=h.score) for h in first)
    count = sum(catalog.families[h.id].available_count > 0 for h in first)
    return PlannedResults(
        groups=(ResultGroup(label="results", families=families, shortfall=4 - count),)
    )
