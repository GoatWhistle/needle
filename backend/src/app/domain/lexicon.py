from collections import defaultdict
from dataclasses import dataclass
from threading import Lock

from rapidfuzz import fuzz, process
from rapidfuzz.distance import DamerauLevenshtein

from app.domain.normalization import normalize, transliterate
from app.domain.search import SearchCatalog, Term


@dataclass(slots=True)
class Lexicon:
    terms: dict[str, Term]
    words: dict[str, set[int]]
    names: dict[int, tuple[str, ...]]
    transcribed: dict[str, str]
    categories: dict[int, set[int]]
    suppliers: dict[str, str]


def build(catalog: SearchCatalog) -> Lexicon:
    terms: dict[str, Term] = {}
    collisions: set[str] = set()
    words: dict[str, set[int]] = defaultdict(set)
    names: dict[int, tuple[str, ...]] = {}
    categories: dict[int, set[int]] = defaultdict(set)
    transcribed: dict[str, str] = {}
    for family in catalog.families.values():
        tokens = tuple(normalize(family.name).split())
        names[family.id] = tokens
        for word in tokens:
            words[word].add(family.id)
        category_id: int | None = family.category_id
        seen: set[int] = set()
        while category_id is not None and category_id not in seen:
            categories[category_id].add(family.id)
            seen.add(category_id)
            category = catalog.categories.get(category_id)
            category_id = category.parent_id if category else None
    for term in catalog.terms.values():
        key = normalize(term.normalized)
        prev = terms.get(key)
        if prev and (prev.kind, prev.target) != (term.kind, term.target):
            collisions.add(key)
        terms[key] = term
    for ambiguous in collisions:
        del terms[ambiguous]
    for word in sorted(words, key=lambda w: (len(words[w]), w)):
        transcribed[transliterate(word)] = word
    suppliers = {term.normalized: term.target for term in terms.values() if term.kind == "vendor"}
    vendors = {(family.vendor, family.vendor_name) for family in catalog.families.values()}
    acronyms: dict[str, set[str]] = defaultdict(set)
    for slug, label in sorted(vendors):
        suppliers.setdefault(normalize(slug), slug)
        display = normalize(label)
        suppliers.setdefault(display, slug)
        title = label.split()
        if title and title[0].isupper() and len(title[0]) >= 3:
            acronyms[normalize(title[0])].add(slug)
        label_words = display.split()
        if len(label_words) == 2 and label_words[0] in {"группа", "лаборатория"}:
            suppliers.setdefault(label_words[1], slug)
    for acronym, owners in acronyms.items():
        if len(owners) == 1:
            suppliers.setdefault(acronym, next(iter(owners)))
    for family in catalog.families.values():
        tokens = names[family.id]
        slug = normalize(family.vendor)
        for size in (2, 3):
            if len(tokens) >= size and "".join(tokens[:size]) == slug:
                suppliers.setdefault(" ".join(tokens[:size]), family.vendor)
    return Lexicon(terms, dict(words), names, transcribed, dict(categories), suppliers)


_latest: tuple[SearchCatalog, Lexicon] | None = None
_lock = Lock()


def lookup(catalog: SearchCatalog) -> Lexicon:
    global _latest
    with _lock:
        if _latest is None or _latest[0] is not catalog:
            _latest = catalog, build(catalog)
        return _latest[1]


def correct(word: str, lexicon: Lexicon) -> str:
    if word in lexicon.words or word in lexicon.terms or len(word) < 4 or not word.isalpha():
        return word
    transcribed = lexicon.transcribed.get(transliterate(word))
    if transcribed:
        return transcribed
    match = process.extractOne(
        word, lexicon.words.keys(), scorer=fuzz.ratio, score_cutoff=88 if len(word) >= 7 else 83
    )
    if match:
        return match[0]
    nearest = process.extractOne(
        word, lexicon.words.keys(), scorer=DamerauLevenshtein.distance, score_cutoff=1
    )
    return nearest[0] if nearest else word
