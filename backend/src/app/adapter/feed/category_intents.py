import json
from pathlib import Path

from app.adapter.feed.search_data import (
    https_source,
    identifier,
    json_array,
    json_object,
    nonempty_text,
)
from app.domain.catalog_identity import catalog_key
from app.domain.category_scope import Capability, CategoryScope
from app.domain.normalization import normalize
from app.domain.search import SearchCatalog


def _flag(value: object, label: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"Invalid {label}: expected a boolean")
    return value


def _capability(raw: object, catalog: SearchCatalog, label: str) -> Capability:
    entry = json_object(raw, {"family_id", "role", "source_url", "excerpt", "domestic"}, label)
    family_id = entry["family_id"]
    if type(family_id) is not int:
        raise ValueError(f"Invalid family ID {family_id!r} in {label}")
    if family_id not in catalog.families:
        raise ValueError(f"Unknown family ID {family_id} in {label}")
    role = identifier(entry["role"], f"{label} role")
    source_url = https_source(entry["source_url"], label)
    excerpt = nonempty_text(entry["excerpt"], f"{label} excerpt")
    domestic = _flag(entry["domestic"], f"{label} domestic")
    return Capability(family_id, role, source_url, excerpt, domestic)


def _aliases(raw: object, scope_id: str, owners: dict[str, str]) -> tuple[str, ...]:
    languages = json_object(raw, {"ru", "en"}, f"{scope_id} aliases")
    aliases: list[str] = []
    raw_keys: set[str] = set()
    for language in ("ru", "en"):
        for value in json_array(languages[language], f"{scope_id} {language} aliases"):
            alias = nonempty_text(value, f"{scope_id} alias")
            surface = catalog_key(alias)
            normalized = normalize(alias)
            if not surface or not normalized:
                raise ValueError(f"Empty normalized alias {alias!r} in {scope_id}")
            if surface in raw_keys:
                raise ValueError(f"Duplicate alias {alias!r} in {scope_id}")
            raw_keys.add(surface)
            for key in (surface, normalized):
                owner = owners.setdefault(key, scope_id)
                if owner != scope_id:
                    raise ValueError(f"Conflicting alias {alias!r} in {scope_id} and {owner}")
            aliases.append(alias)
    return tuple(aliases)


def _category_ids(raw: object, catalog: SearchCatalog, scope_id: str) -> tuple[int, ...]:
    ids: list[int] = []
    for value in json_array(raw, f"{scope_id} category IDs"):
        if type(value) is not int:
            raise ValueError(f"Invalid category ID {value!r} in {scope_id}")
        if value not in catalog.categories:
            raise ValueError(f"Unknown category ID {value} in {scope_id}")
        if value in ids:
            raise ValueError(f"Duplicate category ID {value} in {scope_id}")
        ids.append(value)
    return tuple(ids)


def _scope(raw: object, catalog: SearchCatalog, owners: dict[str, str]) -> CategoryScope:
    entry = json_object(
        raw, {"id", "aliases", "category_ids", "include_descendants", "capabilities"}, "scope"
    )
    scope_id = identifier(entry["id"], "scope ID")
    alias_values = _aliases(entry["aliases"], scope_id, owners)
    category_ids = _category_ids(entry["category_ids"], catalog, scope_id)
    include_descendants = _flag(entry["include_descendants"], f"{scope_id} include descendants")
    capabilities: list[Capability] = []
    roles: set[tuple[int, str]] = set()
    for raw_capability in json_array(
        entry["capabilities"], f"{scope_id} capabilities", allow_empty=True
    ):
        capability = _capability(raw_capability, catalog, f"{scope_id} capability")
        role_key = (capability.family_id, capability.role)
        if role_key in roles:
            raise ValueError(
                f"Duplicate role {capability.role!r} for family {capability.family_id} in {scope_id}"
            )
        roles.add(role_key)
        capabilities.append(capability)
    return CategoryScope(
        scope_id, alias_values, category_ids, include_descendants, tuple(capabilities)
    )


def read_category_intents(path: Path, catalog: SearchCatalog) -> tuple[CategoryScope, ...]:
    payload = json_object(
        json.loads(path.read_text(encoding="utf-8")), {"version", "scopes"}, str(path)
    )
    version = payload["version"]
    if type(version) is not int or version != 1:
        raise ValueError(f"Unsupported category intent version {version!r} in {path}")
    scopes: dict[str, CategoryScope] = {}
    owners: dict[str, str] = {}
    for raw_scope in json_array(payload["scopes"], "scopes"):
        scope = _scope(raw_scope, catalog, owners)
        if scope.id in scopes:
            raise ValueError(f"Duplicate scope {scope.id!r} in {path}")
        scopes[scope.id] = scope
    return tuple(scopes.values())
