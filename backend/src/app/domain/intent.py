from collections import Counter
from math import log

from app.domain.catalog_identity import catalog_key
from app.domain.lexicon import Lexicon, correct, lookup
from app.domain.normalization import layout, normalize
from app.domain.search import Intent, SearchCatalog, Term

_CATEGORY_NAMES = {
    "бэкап": "Программное обеспечение для резервного копирования",
    "резервный копирование": "Программное обеспечение для резервного копирования",
    "антивирус": "Антивирусы для организаций",
    "виртуализация": "Программы для виртуализации",
}
_EDITION_WORDS = frozenset(
    [
        "воронеж",
        "орел",
        "смоленск",
        "подписка",
        "продление",
        "лицензия",
        "год",
        "мес",
        "месяц",
        "пользователь",
        "устройство",
        "рабочий",
        "место",
        "коробка",
        "электронный",
        "версия",
        "редакция",
    ]
)


def _resolved(term: Term, catalog: SearchCatalog) -> tuple[str | None, int | None, int | None]:
    if term.kind == "vendor":
        return term.target, None, None
    if not term.target.lstrip("-").isdigit():
        return None, None, None
    target = int(term.target)
    if term.kind == "family" and target in catalog.families:
        family = catalog.families[target]
        return family.vendor, family.id, family.category_id
    if term.kind == "category" and target in catalog.categories:
        return None, None, target
    return None, None, None


def _words(text: str, lexicon: Lexicon) -> tuple[str, ...]:
    words = normalize(text).split()
    corrected = []
    for word in words:
        decoded = normalize(layout(word))
        if (
            decoded != word
            and (decoded in lexicon.words or decoded in lexicon.terms)
            and word not in lexicon.words
            and word not in lexicon.terms
        ):
            word = decoded
        corrected.append(correct(word, lexicon))
    return tuple(corrected)


def infer(query: str, catalog: SearchCatalog) -> Intent:
    lex = lookup(catalog)
    tokens = _words(query, lex)
    text = " ".join(tokens)
    attrs = tuple(dict.fromkeys((*catalog_key(query).split(), *normalize(query).split())))
    vendor = family_id = category_id = None
    term = lex.terms.get(text)
    if term:
        vendor, family_id, category_id = _resolved(term, catalog)
    if text == "сервер":
        return Intent(normalized=text, attributes=attrs, confidence=0.65)
    if family_id is None:
        for size in range(min(4, len(tokens)), 0, -1):
            for start in range(len(tokens) - size + 1):
                part = lex.terms.get(" ".join(tokens[start : start + size]))
                if part and part.kind == "vendor":
                    vendor = part.target
                    break
            if vendor:
                break
    if family_id is None and category_id is None:
        for phrase, category_name in _CATEGORY_NAMES.items():
            if phrase in text.split() or f" {phrase} " in f" {text} ":
                category_id = next(
                    (c.id for c in catalog.categories.values() if c.name == category_name), None
                )
                break
    query_words = set(tokens) - _EDITION_WORDS
    for index, token in enumerate(tokens[:-1]):
        if token.isdigit() and tokens[index + 1] in _EDITION_WORDS:
            query_words.discard(token)
    matched = set().union(*(lex.words.get(w, set()) for w in query_words))
    numeric_query = len(query_words) == 1 and text.isdigit() and len(text) >= 3
    matches: list[tuple[float, int]] = []
    for fid in matched:
        f = catalog.families[fid]
        if vendor and f.vendor != vendor:
            continue
        name = lex.names[fid]
        overlap = set(name) & query_words
        uncovered = query_words - overlap
        if uncovered - {normalize(f.vendor)}:
            continue
        if not overlap or (not numeric_query and all(w.isdigit() for w in overlap)):
            continue
        score = sum(log(1 + len(lex.names) / len(lex.words[w])) for w in overlap)
        score += 2 * (tuple(name[: len(tokens)]) == tokens)
        score += 1 / (1 + len(name)) + 0.1 * bool(f.available_count)
        if numeric_query:
            score += 2 * (len(name) > 1 and name[1] == text and name[0] == normalize(f.vendor))
            score += 0.5 * ("family" in name or "семья" in name)
        matches.append((score, fid))
    matches.sort(reverse=True)
    if not vendor and matches:
        owners = Counter(catalog.families[fid].vendor for _, fid in matches)
        if len(owners) == 1:
            vendor = next(iter(owners))
    if not family_id and matches and (not term or term.kind != "category"):
        best = catalog.families[matches[0][1]]
        exact = set(lex.names[best.id]) == query_words
        brand_only = term is not None and term.kind == "vendor" and len(matches) > 1
        family_series = (
            category_id
            and len(matches) > 1
            and all(catalog.families[fid].category_id == category_id for _, fid in matches)
        )
        if (
            not brand_only
            and not family_series
            and (exact or len(matches) == 1 or len(query_words) > 1 or numeric_query)
        ):
            family_id, vendor, category_id = best.id, best.vendor, best.category_id
    if vendor and not (matches or term or category_id):
        vendor = None
    confidence = 0.98 if family_id or term else 0.85 if category_id or vendor else 0.35
    return Intent(
        normalized=text,
        attributes=attrs,
        vendor=vendor,
        family_id=family_id,
        category_id=category_id,
        confidence=confidence,
    )
