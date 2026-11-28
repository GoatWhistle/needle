from __future__ import annotations

from functools import lru_cache
from typing import TYPE_CHECKING

from app.domain.category_scope import CategoryScope, ScopeMatch
from app.domain.normalization import normalize
from app.domain.product_tasks import named_line_task

if TYPE_CHECKING:
    from app.domain.search import SearchCatalog, SearchFamily


_OS_ROLES = {
    "desktop": ("настольная ОС", "настольная операционная система", "desktop OS"),
    "server": ("серверная ОС", "серверная операционная система", "server OS"),
    "education": ("для образования", "education"),
}

_ROLE_TERMS: dict[str, dict[str, tuple[str, ...]]] = {
    "operating_systems": _OS_ROLES,
    "linux_os": _OS_ROLES,
    "cad": {"modeling": ("трехмерный", "3d", "3д", "трех измерениях")},
    "accounting": {"housing": ("жкх", "управляющая компания")},
    "mail": {
        "server": ("почтовый сервер", "self hosted", "on premises", "свой сервер"),
        "hosted": ("облачная почта", "хостинг почты", "hosted mail"),
        "client": ("почтовый клиент", "mail client"),
    },
    "vpn": {
        "client": ("клиент", "client"),
        "gateway": ("шлюз", "gateway"),
        "server": ("сервер", "server"),
    },
    "endpoint": {
        "home": ("домашний", "home"),
        "workstation": ("рабочая станция", "рабочий компьютер", "workstation", "office pc"),
    },
}


def contains(reading: str, phrase: str) -> bool:
    return bool(phrase and f" {phrase} " in f" {reading} ")


@lru_cache(maxsize=32)
def _aliases(scope: CategoryScope) -> tuple[str, ...]:
    return tuple(dict.fromkeys(normalize(alias) for alias in scope.aliases))


def scope_role(scope: str, reading: str) -> str | None:
    for role, phrases in _ROLE_TERMS.get(scope, {}).items():
        if any(contains(reading, normalize(phrase)) for phrase in phrases):
            return role
    return None


def resolve_category_intent(
    raw: str,
    guarded: str,
    catalog: SearchCatalog,
    *,
    source: int | None = None,
    vendor: str | None = None,
    replacement: bool = False,
) -> tuple[ScopeMatch, ...]:
    if not catalog.scopes:
        return ()
    reading = " ".join(
        normalize("бухгалтерский учёт") if w.replace("ё", "е") == "бухучет" else w
        for w in normalize(raw).split()
    )
    words = set(reading.split())
    if words & {"принтер", "мфу", "printer"} and words & {"лазерный", "laser"}:
        return (ScopeMatch("laser_printer", None, source, None, "laser", vendor),)
    domestic = bool({"отечественный", "российский", "импортозамещение", "domestic"} & words)
    matches: dict[str, tuple[int, ScopeMatch]] = {}
    for scope in catalog.scopes:
        aliases = [a for a in _aliases(scope) if contains(reading, a) or contains(guarded, a)]
        named = source is not None and any(c.family_id == source for c in scope.capabilities)
        role = scope_role(scope.id, reading)
        supplier_role = (
            vendor
            and role
            and any(
                c.role == role and catalog.families[c.family_id].vendor == vendor
                for c in scope.capabilities
            )
        )
        if not (aliases or named and replacement or supplier_role):
            continue
        phrase = max(aliases, key=lambda a: (len(a.split()), len(a)), default="")
        missing = next(
            (
                word
                for word in reading.split()
                if not replacement
                and word.isascii()
                and word.isalpha()
                and word not in phrase.split()
                and named_line_task(word) == scope.id
                and not any(
                    word in normalize(catalog.families[c.family_id].name).split()
                    for c in scope.capabilities
                )
            ),
            None,
        )
        match = ScopeMatch(
            scope.id,
            role,
            source,
            "domestic" if domestic else None,
            phrase or (catalog.families[source].name if source is not None else role or ""),
            vendor,
            missing,
        )
        matches[scope.id] = (len(phrase.split()) + int(named and replacement) * 100, match)
    size = max((strength for strength, _ in matches.values()), default=0)
    return tuple(m for strength, m in matches.values() if strength == size)


def _laser(family: SearchFamily) -> bool:
    if family.product_type != "hardware":
        return False
    title = normalize(family.name)
    if set(title.split()) & {"картридж", "тонер", "запчасть", "комплект", "барабан"}:
        return False
    evidence = set(normalize(" ".join((family.name, family.category, *family.attributes))).split())
    return bool(evidence & {"лазерный", "laser"} and evidence & {"принтер", "мфу", "printer"})


def capable_families(
    match: ScopeMatch, catalog: SearchCatalog, *, replacement: bool = False
) -> tuple[int, ...]:
    if match.missing_name:
        return ()
    if match.id == "laser_printer":
        ids = (f.id for f in catalog.families.values() if _laser(f))
    else:
        scope = next((s for s in catalog.scopes if s.id == match.id), None)
        if scope is None:
            return ()
        ids = (
            c.family_id
            for c in scope.capabilities
            if (match.role is None or c.role == match.role)
            and (match.origin_filter is None or c.domestic)
            and not (match.id == "endpoint" and match.role is None and c.role == "home")
            and not (
                match.line is None and match.id == "accounting"
                and match.role is None and c.role == "housing"
            )
            and not (match.id == "mail" and match.role is None and c.role == "client")
        )
    return tuple(
        dict.fromkeys(
            i
            for i in ids
            if (not replacement or i != match.source_family_id)
            and (not replacement or match.line is None or i not in match.line.family_ids)
            and (not match.vendor or (catalog.families[i].vendor == match.vendor) != replacement)
        )
    )


def nominated_scopes(family_ids: tuple[int, ...], catalog: SearchCatalog) -> tuple[str, ...]:
    ranks = {fid: rank for rank, fid in enumerate(family_ids)}
    scores = [
        (min(ranks[c.family_id] for c in s.capabilities if c.family_id in ranks), s.id)
        for s in catalog.scopes
        if any(c.family_id in ranks for c in s.capabilities)
    ]
    return tuple(id_ for _, id_ in sorted(scores)[:8])
