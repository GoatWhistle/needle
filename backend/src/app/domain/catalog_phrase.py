from collections.abc import Iterable, Sequence

from app.domain.catalog_identity import catalog_key
from app.domain.catalog_phrase_index import Phrase, phrase_forms, phrase_index
from app.domain.keyboard import interpret_words
from app.domain.lexicon import lookup
from app.domain.normalization import normalize
from app.domain.search import CorrectionDecision, SearchCatalog

_VERSION_WORDS = {"v", "ver", "version", "версия", "версии", "версией", "редакция"}


def _readings(raw: Phrase, corrected: dict[str, str]) -> Iterable[Phrase]:
    yield raw
    for i in range(1, len(raw) - 1):
        if raw[i] in _VERSION_WORDS and raw[i + 1].isdecimal():
            yield from phrase_forms(" ".join((*raw[:i], *raw[i + 1 :])))
    if all(normalize(word) for word in raw):
        yield from phrase_forms(" ".join(raw))
        if len(raw) > 1:
            repaired = " ".join(
                corrected.get(word, corrected.get(normalize(word), word)) for word in raw
            )
            yield from phrase_forms(repaired)


def unmatched_version(words: Phrase) -> bool:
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
    index = phrase_index(catalog)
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
            has_version = unmatched_version(words[end:])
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
    return (family_id, owner) if supplier is None or supplier == owner else (None, supplier)
