from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from threading import Lock

from app.domain.catalog_identity import catalog_key
from app.domain.keyboard import interpret_words
from app.domain.lexicon import lookup
from app.domain.normalization import is_known_cyrillic_word, normalize, transliterate
from app.domain.search import CorrectionDecision, SearchCatalog

_GENERIC = frozenset(
    [
        "addon",
        "all",
        "app",
        "application",
        "backup",
        "base",
        "basic",
        "business",
        "client",
        "cloud",
        "contract",
        "copy",
        "data",
        "desktop",
        "edition",
        "email",
        "endpoint",
        "enterprise",
        "family",
        "file",
        "home",
        "internet",
        "license",
        "mail",
        "meeting",
        "network",
        "office",
        "online",
        "personal",
        "platform",
        "premium",
        "pro",
        "professional",
        "protection",
        "remote",
        "security",
        "server",
        "service",
        "small",
        "software",
        "standard",
        "storage",
        "studio",
        "suite",
        "support",
        "system",
        "team",
        "tools",
        "update",
        "user",
        "version",
        "web",
        "vpn",
        "antivirus",
    ]
)
_VERSION_WORDS = {"v", "ver", "version", "версия", "версии", "версией", "редакция"}
type Phrase = tuple[str, ...]


@dataclass(slots=True)
class PhraseIndex:
    families: dict[Phrase, set[int]]
    prefixes: dict[Phrase, set[int]]
    vendors: dict[Phrase, set[str]]
    maximum: int


_latest: tuple[SearchCatalog, PhraseIndex] | None = None
_lock = Lock()


def _distinctive(word: str) -> bool:
    return word not in _GENERIC and not word.isdecimal() and not is_known_cyrillic_word(word)


def _forms(surface: str) -> Iterable[Phrase]:
    for text in {catalog_key(surface), normalize(surface), transliterate(catalog_key(surface))}:
        phrase = tuple(text.split())
        if phrase:
            yield phrase


def _identifiers(phrase: Phrase, categories: set[Phrase]) -> Iterable[Phrase]:
    if phrase not in categories and any(map(_distinctive, phrase)):
        yield phrase
        transcribed = tuple(map(transliterate, phrase))
        if all(transcribed) and transcribed not in categories:
            yield transcribed


def _literal_forms(surface: str) -> set[Phrase]:
    return {tuple(catalog_key(surface).split()), tuple(normalize(surface).split())} - {()}


def _build(catalog: SearchCatalog) -> PhraseIndex:
    families: dict[Phrase, set[int]] = defaultdict(set)
    prefixes: dict[Phrase, set[int]] = defaultdict(set)
    vendors: dict[Phrase, set[str]] = defaultdict(set)
    category_words = {
        phrase for category in catalog.categories.values() for phrase in _forms(category.name)
    }
    supplier_labels: set[tuple[str, str]] = set()
    for family in catalog.families.values():
        supplier_labels.update(
            ((family.vendor, family.vendor), (family.vendor_name, family.vendor))
        )
        title = family.vendor_name.split()
        if title and title[0].isupper() and len(title[0]) >= 3:
            supplier_labels.add((title[0], family.vendor))
        for phrase in _literal_forms(family.name):
            for identifier in _identifiers(phrase, category_words):
                families[identifier].add(family.id)
            for size in range(2, len(phrase)):
                if phrase[size - 1].isdecimal() and phrase[size].isdecimal():
                    continue
                for identifier in _identifiers(phrase[:size], category_words):
                    prefixes[identifier].add(family.id)
    for term in catalog.terms.values():
        if term.kind == "vendor":
            supplier_labels.add((term.normalized, term.target))
        elif term.kind == "family" and term.target.lstrip("-").isdecimal():
            family_id = int(term.target)
            if family_id not in catalog.families:
                continue
            for surface in {term.normalized, term.surface}:
                for phrase in _literal_forms(surface):
                    for identifier in _identifiers(phrase, category_words):
                        families[identifier].add(family_id)
    for label, slug in supplier_labels:
        for phrase in _literal_forms(label):
            for identifier in _identifiers(phrase, category_words):
                vendors[identifier].add(slug)
    maximum = max((len(phrase) for table in (families, vendors) for phrase in table), default=0)
    return PhraseIndex(dict(families), dict(prefixes), dict(vendors), maximum)


def _index(catalog: SearchCatalog) -> PhraseIndex:
    global _latest
    with _lock:
        if _latest is None or _latest[0] is not catalog:
            _latest = catalog, _build(catalog)
        return _latest[1]


def _readings(raw: Phrase, corrected: dict[str, str]) -> Iterable[Phrase]:
    yield raw
    for i in range(1, len(raw) - 1):
        if raw[i] in _VERSION_WORDS and raw[i + 1].isdecimal():
            yield from _forms(" ".join((*raw[:i], *raw[i + 1 :])))
    if all(normalize(word) for word in raw):
        yield from _forms(" ".join(raw))
        if len(raw) > 1:
            repaired = " ".join(
                corrected.get(word, corrected.get(normalize(word), word)) for word in raw
            )
            yield from _forms(repaired)


def _unmatched_version(words: Phrase) -> bool:
    if not words:
        return False
    if words[0] in _VERSION_WORDS:
        return len(words) > 1 and words[1].isdecimal()
    if not words[0].isdecimal():
        return False
    return (
        len(words) == 1
        or words[1].isdecimal()
        or words[1]
        not in {
            "год",
            "года",
            "лет",
            "месяц",
            "месяца",
            "месяцев",
            "мес",
            "пк",
            "пользователь",
            "пользователей",
            "устройств",
            "users",
            "devices",
            "years",
            "months",
        }
    )


def named_catalog_phrase(
    query: str, catalog: SearchCatalog, *, decisions: Sequence[CorrectionDecision] | None = None
) -> tuple[int | None, str | None]:
    index = _index(catalog)
    words = tuple(catalog_key(query).split())
    if decisions is None:
        edits: list[CorrectionDecision] = []
        interpret_words(query, lookup(catalog), edits)
        decisions = edits
    corrected = {catalog_key(edit.original): edit.proposed for edit in decisions if edit.accepted}
    supplier: str | None = None
    family_id: int | None = None
    family_seen = vendor_seen = False
    for size in range(min(index.maximum + 1, len(words)), 0, -1):
        families: set[int] = set()
        prefixes: set[int] = set()
        vendors: set[str] = set()
        version_blocked = False
        for start in range(len(words) - size + 1):
            end = start + size
            part = words[start:end]
            if not vendor_seen and len(part) > 1 and all(w.isascii() and w.isalpha() for w in part):
                vendors.update(index.vendors.get(("".join(part),), ()))
            has_version = _unmatched_version(words[end:])
            for reading in _readings(part, corrected):
                if not family_seen:
                    exact = index.families.get(reading, ())
                    partial = index.prefixes.get(reading, ())
                    if has_version:
                        version_blocked |= bool(exact or partial)
                    else:
                        families.update(exact)
                        prefixes.update(partial)
                if not vendor_seen:
                    vendors.update(index.vendors.get(reading, ()))
        families = families or prefixes
        if families or version_blocked:
            family_seen = True
            if len(families) == 1:
                family_id = next(iter(families))
        if vendors:
            vendor_seen = True
            if len(vendors) == 1:
                supplier = next(iter(vendors))
        if family_seen and vendor_seen:
            break
    if family_id is None:
        return None, supplier
    owner = catalog.families[family_id].vendor
    return (family_id, owner) if supplier is None or supplier == owner else (None, None)
