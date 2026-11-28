import json
from pathlib import Path

import pytest

from app.adapter.feed.category_intents import read_category_intents
from app.domain.search import SearchCatalog, SearchCategory, SearchFamily


@pytest.fixture
def catalog() -> SearchCatalog:
    family = SearchFamily(
        id=1,
        name="Example",
        vendor="example",
        vendor_name="Example",
        category_id=10,
        category="Mail",
        product_type="software",
        description="",
        variant_count=1,
        available_count=1,
        popularity=0,
        margin=0,
    )
    return SearchCatalog({1: family}, {10: SearchCategory(id=10, name="Mail", parent_id=None)})


def evidence(family_id: int = 1) -> dict[str, object]:
    return {
        "family_id": family_id,
        "role": "server",
        "source_url": "https://example.com/product",
        "excerpt": "Runs a mail server.",
        "domestic": False,
    }


def source(tmp_path: Path, first: dict[str, object], *other: dict[str, object]) -> Path:
    scope = {
        "id": "mail",
        "aliases": {"ru": ["Почтовый сервер"], "en": ["mail server"]},
        "category_ids": [10],
        "include_descendants": True,
        "capabilities": [evidence()],
    }
    path = tmp_path / "capabilities.json"
    payload = {"version": 1, "scopes": [scope | first, *(scope | item for item in other)]}
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_reads_category_scope_with_published_evidence(
    tmp_path: Path, catalog: SearchCatalog
) -> None:
    (loaded,) = read_category_intents(source(tmp_path, {}), catalog)

    assert loaded.id == "mail"
    assert loaded.aliases == ("Почтовый сервер", "mail server")
    assert loaded.category_ids == (10,)
    assert loaded.include_descendants
    (capability,) = loaded.capabilities
    assert capability.family_id == 1
    assert capability.role == "server"
    assert capability.source_url == "https://example.com/product"
    assert capability.excerpt == "Runs a mail server."
    assert not capability.domestic


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"category_ids": [11]}, "Unknown category ID 11"),
        ({"category_ids": [True]}, "Invalid category ID True"),
        ({"capabilities": [evidence(2)]}, "Unknown family ID 2"),
        ({"capabilities": [evidence(), evidence()]}, "Duplicate role 'server'"),
        ({"capabilities": [evidence() | {"excerpt": " "}]}, "nonempty text"),
        ({"capabilities": [evidence() | {"source_url": "file:///product"}]}, "Invalid source URL"),
        ({"capabilities": [evidence() | {"domestic": "true"}]}, "expected a boolean"),
    ],
)
def test_rejects_invalid_evidence_or_anchors(
    tmp_path: Path, catalog: SearchCatalog, changes: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        read_category_intents(source(tmp_path, changes), catalog)


def test_rejects_conflicting_normalized_aliases(tmp_path: Path, catalog: SearchCatalog) -> None:
    path = source(
        tmp_path,
        {},
        {"id": "another", "aliases": {"ru": ["Почтовые серверы"], "en": ["intranet"]}},
    )

    with pytest.raises(ValueError, match="Conflicting alias.*another and mail"):
        read_category_intents(path, catalog)


def test_retains_distinct_roles_in_one_family(tmp_path: Path, catalog: SearchCatalog) -> None:
    path = source(tmp_path, {"capabilities": [evidence(), evidence() | {"role": "hosted"}]})

    (loaded,) = read_category_intents(path, catalog)

    assert [entry.role for entry in loaded.capabilities] == ["server", "hosted"]
