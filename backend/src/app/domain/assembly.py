from collections import Counter
from math import log1p
from typing import Literal

from app.domain.ambiguity import clarify
from app.domain.category_results import category_results
from app.domain.lexicon import lookup
from app.domain.normalization import normalize
from app.domain.product_tasks import product_task, query_task, task_fit
from app.domain.purchase_purpose import PurchasePurpose, identify_purpose, purpose_results
from app.domain.ranking import candidates
from app.domain.search import Hit, Intent, PlannedResults, RankedFamily, ResultGroup, SearchCatalog
from app.domain.supplier_selection import named_supplier, ranked_group
from app.domain.task_results import task_results


def _group(
    label: str,
    category: int | None,
    ranked: list[RankedFamily],
    catalog: SearchCatalog,
    vendor: str | None,
) -> ResultGroup:
    relevant = {r.id: r for r in ranked if r.verdict != "alternative"}
    ordered = sorted(relevant.values(), key=lambda r: (r.verdict != "exact", -r.score, r.id))
    available = [r for r in ordered if catalog.families[r.id].available_count]
    fallback = [r for r in ordered if not catalog.families[r.id].available_count]
    return ranked_group(
        available, catalog, vendor, label=label, category=category,
        fallback=fallback, prefer_three=label == "hardware",
    )


type CandidateVerdict = Literal["exact", "substitute", "irrelevant"]


_TOPIC_NOISE = frozenset(
    {
        "программа",
        "программный",
        "обеспечение",
        "по",
        "для",
        "и",
        "решение",
        "система",
        "сервис",
        "другой",
        "российский",
        "импортозамещение",
        "организация",
    }
)


def _topic(name: str) -> set[str]:
    return set(normalize(name).split()) - _TOPIC_NOISE


def _category_substitutes(
    named: list[RankedFamily],
    ranked: list[RankedFamily],
    excluded: frozenset[int],
    catalog: SearchCatalog,
) -> list[RankedFamily]:
    categories = Counter(catalog.families[r.id].category_id for r in named)
    category, _ = categories.most_common(1)[0]
    topic = _topic(catalog.categories[category].name)
    related = {
        c.id for c in catalog.categories.values() if c.id == category or topic & _topic(c.name)
    }
    present = {r.id for r in ranked} | excluded
    return [
        RankedFamily(
            id=f.id,
            verdict="substitute",
            score=-2 + (f.category_id == category) * 0.5 + log1p(f.available_count) * 0.1,
        )
        for f in catalog.families.values()
        if f.category_id in related
        and f.available_count
        and f.id not in present
        and f.product_type == catalog.families[named[0].id].product_type
    ]


def assemble(
    intent: Intent,
    hits: list[Hit],
    catalog: SearchCatalog,
    verdicts: dict[int, CandidateVerdict] | None = None,
) -> PlannedResults:
    if intent.scopes:
        return category_results(intent, hits, catalog)
    lex = lookup(catalog)
    purpose = identify_purpose(intent.normalized, lex)
    if purpose and not intent.explicit_replacement:
        return purpose_results(purpose, catalog)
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
    supplier = named_supplier(intent, lex)
    if (
        not ranked
        and supplier
        and not verdicts
        and intent.family_id is None
        and intent.category_id is None
    ):
        return purpose_results(PurchasePurpose("missing", supplier), catalog)
    groups = clarify(intent, hits, ranked, catalog, lex, excluded)
    if groups:
        return PlannedResults(
            ambiguous=True,
            groups=tuple(
                _group(label, category, items, catalog, supplier)
                for (label, category), items in groups.items()
            ),
        )
    available = [
        r for r in ranked if catalog.families[r.id].available_count and r.verdict != "alternative"
    ]
    words = intent.normalized.split()
    named_purpose = supplier and any(
        query_task(" ".join(words[start:])) for start in range(len(words))
    )
    named = available or [r for r in ranked if r.verdict == "exact"]
    if (
        named
        and len(available) < 4
        and (intent.family_id is not None or intent.vendor or named_purpose)
    ):
        tasks = {product_task(catalog.families[r.id]) for r in named}
        if len(tasks) == 1 and (task := tasks.pop()) is not None:
            present = {r.id for r in ranked} | excluded
            ranked.extend(
                RankedFamily(
                    id=f.id,
                    verdict="substitute",
                    score=-1 + task_fit(task, f, intent.normalized) * 0.1,
                )
                for f in catalog.families.values()
                if f.available_count and f.id not in present and product_task(f) == task
            )
        elif not available:
            ranked.extend(_category_substitutes(named, ranked, excluded, catalog))
    landing = intent.category_id if intent.family_id is None else None
    return PlannedResults(
        groups=(_group("results", landing, ranked, catalog, supplier),),
        first_category=landing,
        category_vendor=intent.vendor if landing else None,
    )
