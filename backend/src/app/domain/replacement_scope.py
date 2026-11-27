from dataclasses import replace

from app.domain.lexicon import Lexicon
from app.domain.search import Intent, SearchCatalog, Term


def replacement_scope(intent: Intent, lex: Lexicon, catalog: SearchCatalog) -> Intent | None:
    if intent.family_id is not None or intent.vendor or intent.category_id is not None:
        return None
    words = intent.normalized.split()
    if len(words) < 2:
        return None
    terms: list[Term] = []
    for size in range(min(8, len(words) - 1), 0, -1):
        for start in range(len(words) - size + 1):
            term = lex.terms.get(" ".join(words[start : start + size]))
            if term:
                terms.append(term)
    vendors = {term.target for term in terms if term.kind == "vendor"}
    if len(vendors) > 1:
        return None
    vendor = next(iter(vendors), None)
    for term in terms:
        if not term.target.lstrip("-").isdigit():
            continue
        if term.kind == "family":
            family = catalog.families.get(int(term.target))
            if family and (vendor is None or vendor == family.vendor):
                return replace(
                    intent,
                    family_id=family.id,
                    category_id=family.category_id,
                    vendor=family.vendor,
                )
        if term.kind == "category" and int(term.target) in catalog.categories:
            return replace(intent, category_id=int(term.target), vendor=vendor)
    return replace(intent, vendor=vendor) if vendor else None
