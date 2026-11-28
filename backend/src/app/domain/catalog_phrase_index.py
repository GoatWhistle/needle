from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from threading import Lock

from app.domain.catalog_identity import catalog_key
from app.domain.normalization import is_known_cyrillic_word, normalize, transliterate
from app.domain.search import SearchCatalog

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


def phrase_forms(surface: str) -> Iterable[Phrase]:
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
        phrase for category in catalog.categories.values() for phrase in phrase_forms(category.name)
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


def phrase_index(catalog: SearchCatalog) -> PhraseIndex:
    global _latest
    with _lock:
        if _latest is None or _latest[0] is not catalog:
            _latest = catalog, _build(catalog)
        return _latest[1]
