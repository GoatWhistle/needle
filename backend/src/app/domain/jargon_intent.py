from dataclasses import replace
from functools import lru_cache

from app.domain.catalog_identity import catalog_key
from app.domain.catalog_phrase import unmatched_version
from app.domain.category_intent import contains, scope_role
from app.domain.category_scope import ScopeMatch
from app.domain.jargon import JargonDictionary, JargonEntry, ProductLine
from app.domain.normalization import normalize
from app.domain.product_tasks import replacement_subject
from app.domain.search import Intent, SearchCatalog

_PREFIX = {"buy", "find", "купить", "найти", "подобрать", "ищу", "нужен", "нужна", "нужны"}
_REFERENCES = {"для", "под", "на", "for", "with"}


@lru_cache(maxsize=4)
def _entry_keys(dictionary: JargonDictionary) -> tuple[tuple[tuple[str, ...], JargonEntry], ...]:
    return tuple((tuple(catalog_key(entry.form).split()), entry) for entry in dictionary.entries)


def _subject(raw: str) -> tuple[str, ...]:
    words = tuple((replacement_subject(raw) or raw).split())
    while words and words[0] in _PREFIX:
        words = words[1:]
    return words


def _matches(words: tuple[str, ...], key: tuple[str, ...], entry: JargonEntry) -> bool:
    if entry.match == "standalone":
        return words == key
    if any(
        words[start : start + len(key)] == key
        and (start == 0 or words[start - 1] not in _REFERENCES)
        for start in range(len(words) - len(key) + 1)
    ):
        return True
    return entry.kind == "task_phrase" and contains(
        normalize(" ".join(words)), normalize(entry.form)
    )


def _entry(words: tuple[str, ...], dictionary: JargonDictionary) -> JargonEntry | None:
    candidates = [
        (len(key), entry) for key, entry in _entry_keys(dictionary) if _matches(words, key, entry)
    ]
    weight = max((weight for weight, _ in candidates), default=0)
    best = [entry for size, entry in candidates if size == weight]
    if len({entry.target for entry in best}) == 1:
        return best[0]
    return None


def jargon_intent(
    raw: str,
    base: Intent,
    catalog: SearchCatalog,
    *,
    family_id: int | None,
    vendor: str | None,
    matches: tuple[ScopeMatch, ...],
    replacement: bool,
) -> Intent | None:
    subject = _subject(raw)
    entry = _entry(subject, catalog.jargon)
    if entry is None or entry.target.kind == "line":
        line = next(
            (
                line
                for line in catalog.jargon.lines
                if (entry and entry.target.id == line.id)
                or (entry is None and " ".join(subject) == catalog_key(line.name))
            ),
            None,
        )
        return (
            _line_intent(line, entry, subject, base, family_id, raw, replacement) if line else None
        )
    target = entry.target
    if target.kind == "vendor":
        if family_id is not None or vendor is not None or base.vendor == target.id:
            return None
        return replace(
            base,
            scopes=tuple(replace(m, vendor=target.id) for m in matches),
            vendor=target.id,
            explicit_replacement=replacement,
            confidence=0.9,
            dictionary_form=entry.form,
            corrected_query=None,
        )
    if entry.match == "phrase" and family_id is not None:
        return None
    if entry.match == "phrase" and matches:
        if len(matches) == 1 and matches[0].id == target.id:
            return replace(
                base,
                scopes=matches,
                task=None,
                family_id=None,
                vendor=vendor,
                category_id=None,
                explicit_replacement=replacement,
                confidence=0.9,
                dictionary_form=entry.form,
            )
        return None
    reading = normalize(raw)
    match = ScopeMatch(
        target.id,
        scope_role(target.id, reading),
        None,
        _origin(reading),
        entry.form,
    )
    return replace(
        base,
        scopes=(match,),
        task=None,
        family_id=None,
        vendor=None,
        category_id=None,
        explicit_replacement=replacement,
        confidence=0.9,
        dictionary_form=entry.form,
        corrected_query=None,
    )


def _origin(reading: str) -> str | None:
    words = {"отечественный", "российский", "импортозамещение", "domestic"}
    return "domestic" if words.intersection(reading.split()) else None


def _line_intent(
    line: ProductLine,
    entry: JargonEntry | None,
    subject: tuple[str, ...],
    base: Intent,
    family_id: int | None,
    raw: str,
    replacement: bool,
) -> Intent | None:
    surface = entry.form if entry else line.name
    tokens = tuple(catalog_key(surface).split())
    exact_subject = subject == tokens
    if not exact_subject:
        if family_id is not None and family_id not in line.family_ids:
            return None
        start = next((i for i, word in enumerate(subject) if word == tokens[0]), len(subject))
        suffix = subject[start + len(tokens) :]
        if family_id is None and unmatched_version(suffix):
            return None
    family_id = next(
        (fid for fid in (family_id, base.family_id) if fid in line.family_ids),
        line.family_ids[0] if len(line.family_ids) == 1 else None,
    )
    reading = normalize(raw)
    form = normalize(surface)
    normalized = f" {reading} ".replace(f" {form} ", f" {normalize(line.name)} ", 1).strip()
    match = ScopeMatch(line.scope, line.role, family_id, _origin(reading), surface, line=line)
    return replace(
        base,
        normalized=normalized,
        scopes=(match,),
        task=None,
        family_id=family_id,
        vendor=None,
        category_id=None,
        explicit_replacement=replacement,
        confidence=0.98,
        dictionary_form=surface,
        corrected_query=None,
    )
