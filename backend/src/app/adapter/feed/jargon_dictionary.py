import json
from collections.abc import Sequence
from pathlib import Path, PurePosixPath
from typing import Literal, cast

from app.adapter.feed.search_data import (
    https_source,
    identifier,
    json_array,
    json_object,
    nonempty_text,
)
from app.domain.catalog_identity import catalog_key
from app.domain.jargon import (
    JargonDictionary,
    JargonEntry,
    JargonKind,
    JargonTarget,
    Language,
    MatchMode,
    ProductLine,
    TargetType,
)
from app.domain.normalization import normalize
from app.domain.search import SearchCatalog

type VersionedReference = Literal["backend", "brief", "work", "docs"]
_REPO_ROOTS: frozenset[VersionedReference] = frozenset({"backend", "brief", "work", "docs"})


def _source(value: object, label: str) -> str:
    source = nonempty_text(value, f"{label} source")
    if source.startswith("repo:"):
        path = PurePosixPath(source.removeprefix("repo:").split("#", 1)[0])
        if len(path.parts) < 2 or path.parts[0] not in _REPO_ROOTS or ".." in path.parts:
            raise ValueError(f"Invalid repository source in {label}: {source!r}")
        return source
    return https_source(source, label)


def _choice(value: object, allowed: Sequence[str], label: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


def _line(value: object, catalog: SearchCatalog) -> ProductLine:
    raw = json_object(
        value, {"id", "name", "scope", "role", "family_ids", "source"}, "product line"
    )
    id_ = identifier(raw["id"], "product line ID")
    name = nonempty_text(raw["name"], f"{id_} name")
    if not catalog_key(name):
        raise ValueError(f"Invalid name for line {id_}")
    scope_id = identifier(raw["scope"], f"{id_} scope")
    scope = next((scope for scope in catalog.scopes if scope.id == scope_id), None)
    if scope is None:
        raise ValueError(f"Unknown scope {scope_id!r} for line {id_}")
    role = identifier(raw["role"], f"{id_} role") if raw["role"] is not None else None
    reviewed = {cap.family_id for cap in scope.capabilities if role is None or cap.role == role}
    if role and not reviewed:
        raise ValueError(f"Role {role!r} outside reviewed scope {scope_id} for line {id_}")
    ids: list[int] = []
    for family in json_array(raw["family_ids"], f"{id_} families", allow_empty=True):
        if type(family) is not int or family not in reviewed:
            raise ValueError(f"Family {family!r} outside reviewed scope {scope_id} for line {id_}")
        if family in ids:
            raise ValueError(f"Duplicate family {family} for line {id_}")
        ids.append(family)
    return ProductLine(id_, name, scope_id, role, tuple(ids), _source(raw["source"], id_))


def _entry(value: object, targets: dict[TargetType, set[str]]) -> JargonEntry:
    fields = {"form", "target", "kind", "language", "source", "match"}
    raw = json_object(value, fields, "jargon entry")
    form = nonempty_text(raw["form"], "jargon form")
    if not catalog_key(form) or not normalize(form):
        raise ValueError(f"Empty normalized jargon form {form!r}")
    target = json_object(raw["target"], {"kind", "id"}, f"{form} target")
    target_kind = cast(
        TargetType, _choice(target["kind"], ("scope", "line", "vendor"), "target kind")
    )
    target_id = identifier(target["id"], f"{form} target ID")
    if target_id not in targets[target_kind]:
        raise ValueError(f"Unknown {target_kind} {target_id!r} in form {form!r}")
    kind = cast(
        JargonKind,
        _choice(
            raw["kind"],
            ("slang", "abbreviation", "transliteration", "typo", "task_phrase"),
            "entry kind",
        ),
    )
    language = cast(Language, _choice(raw["language"], ("ru", "en"), "language"))
    match = cast(MatchMode, _choice(raw["match"], ("standalone", "phrase"), "match"))
    return JargonEntry(
        form,
        JargonTarget(target_kind, target_id),
        kind,
        language,
        _source(raw["source"], form),
        match,
    )


def read_jargon_dictionary(path: Path, catalog: SearchCatalog) -> JargonDictionary:
    raw = json_object(
        json.loads(path.read_text(encoding="utf-8")), {"version", "entries", "lines"}, str(path)
    )
    version = raw["version"]
    if type(version) is not int or version != 1:
        raise ValueError(f"Unsupported jargon dictionary version {version!r} in {path}")
    targets: dict[TargetType, set[str]] = {
        "line": set(),
        "scope": {scope.id for scope in catalog.scopes},
        "vendor": {family.vendor for family in catalog.families.values()},
    }
    lines: list[ProductLine] = []
    owners: dict[str, JargonTarget] = {}
    for value in json_array(raw["lines"], "lines", allow_empty=True):
        line = _line(value, catalog)
        if line.id in targets["line"] or catalog_key(line.name) in owners:
            raise ValueError(f"Duplicate product line {line.id!r}")
        targets["line"].add(line.id)
        owners[catalog_key(line.name)] = JargonTarget("line", line.id)
        lines.append(line)
    forms: set[str] = set()
    entries: list[JargonEntry] = []
    for value in json_array(raw["entries"], "entries"):
        entry = _entry(value, targets)
        key = catalog_key(entry.form)
        if key in forms:
            raise ValueError(f"Duplicate jargon form {entry.form!r}")
        forms.add(key)
        keys = (key, normalize(entry.form)) if entry.kind == "task_phrase" else (key,)
        if any(owners.setdefault(key, entry.target) != entry.target for key in keys):
            raise ValueError(f"Conflicting jargon form {entry.form!r}")
        entries.append(entry)
    return JargonDictionary(tuple(entries), tuple(lines))
