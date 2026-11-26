from collections import Counter
from collections.abc import Sequence

from app.domain.lexicon import Lexicon
from app.domain.search import Intent, RankedFamily, SearchCatalog


def named_supplier(intent: Intent, lex: Lexicon) -> str | None:
    if intent.explicit_replacement:
        return None
    words = intent.normalized.split()
    for size in range(min(8, len(words)), 0, -1):
        for start in range(len(words) - size + 1):
            phrase = " ".join(words[start : start + size])
            term = lex.terms.get(phrase)
            if term and term.kind == "vendor":
                return term.target
            if vendor := lex.suppliers.get(phrase):
                return vendor
    return None


def select_suppliers(
    ordered: Sequence[RankedFamily],
    catalog: SearchCatalog,
    named_vendor: str | None = None,
    *,
    prefer_three: bool = False,
) -> tuple[RankedFamily, ...]:
    chosen: list[RankedFamily] = []
    counts: Counter[str] = Counter()
    for maximum in (1, 2) if prefer_three else (2,):
        for candidate in ordered:
            vendor = catalog.families[candidate.id].vendor
            if candidate in chosen or (vendor != named_vendor and counts[vendor] >= maximum):
                continue
            chosen.append(candidate)
            counts[vendor] += 1
            if len(chosen) == 4:
                return tuple(chosen)
    return tuple(chosen)
