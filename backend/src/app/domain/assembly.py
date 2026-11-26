from typing import Literal

from app.domain.ambiguity import clarify
from app.domain.lexicon import lookup
from app.domain.ranking import candidates
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog
from app.domain.task_results import task_results


def _group(
    label: str, category: int | None, ranked: list[RankedFamily], catalog: SearchCatalog
) -> ResultGroup:
    relevant = {r.id: r for r in ranked if r.verdict != "alternative"}
    ordered = sorted(relevant.values(), key=lambda r: (r.verdict != "exact", -r.score, r.id))
    priced = [r for r in ordered if catalog.families[r.id].available_count][:4]
    fallback = [r for r in ordered if not catalog.families[r.id].available_count][:4]
    return ResultGroup(
        label=label,
        category_id=category,
        families=tuple(priced or fallback),
        shortfall=4 - len(priced),
    )


type CandidateVerdict = Literal["exact", "substitute", "irrelevant"]


def assemble(
    intent: Intent,
    hits: list[Hit],
    catalog: SearchCatalog,
    verdicts: dict[int, CandidateVerdict] | None = None,
) -> PlannedResults:
    lex = lookup(catalog)
    scoped = task_results(intent, hits, catalog, lex)
    if scoped is not None:
        return scoped
    ranked = candidates(intent, hits, catalog, lex)
    if verdicts:
        existing = {candidate.id: candidate for candidate in ranked}
        hit_scores = {hit.id: hit.score for hit in hits if hit.kind == "family"}
        for fid, verdict in verdicts.items():
            prior = existing.pop(fid, None)
            if verdict == "irrelevant" or fid not in hit_scores:
                continue
            if not catalog.families[fid].available_count and fid != intent.family_id:
                continue
            score = prior.score if prior else hit_scores[fid]
            existing[fid] = RankedFamily(id=fid, verdict=verdict, score=score)
        tiers = {"exact": 0, "substitute": 1, "alternative": 2}
        ranked = sorted(existing.values(), key=lambda r: (tiers[r.verdict], -r.score, r.id))
    excluded = frozenset(
        fid for fid, verdict in (verdicts or {}).items() if verdict == "irrelevant"
    )
    groups = clarify(intent, hits, ranked, catalog, lex, excluded)
    if groups:
        return PlannedResults(
            ambiguous=True,
            groups=tuple(
                _group(label, category, items, catalog)
                for (label, category), items in groups.items()
            ),
        )
    landing = intent.category_id if intent.family_id is None else None
    return PlannedResults(
        groups=(_group("results", landing, ranked, catalog),),
        first_category=landing,
        category_vendor=intent.vendor if landing else None,
    )
