import json
from dataclasses import replace
from pathlib import Path

import pytest
from tests.unit.domain.test_category_scope import scope
from tests.unit.domain.test_search_rules import catalog, family

from app.adapter.feed.jargon_dictionary import read_jargon_dictionary

ENTRY = {
    "form": "мдаемон",
    "target": {"kind": "line", "id": "mdaemon"},
    "kind": "transliteration",
    "language": "ru",
    "source": "https://example.com/usage",
    "match": "phrase",
}
LINE = {
    "id": "mdaemon",
    "name": "MDaemon",
    "scope": "mail",
    "role": "server",
    "family_ids": [1, 2],
    "source": "https://example.com/server",
}
CATALOG = replace(
    catalog(family(1, "MDaemon Server"), family(2, "MDaemon"), family(3, "Mail Add-on")),
    scopes=(scope("mail", "почта", (1, "server", False), (2, "server", False)),),
)


def write(path: Path, **changes: object) -> Path:
    path.write_text(
        json.dumps({"version": 1, "entries": [ENTRY], "lines": [LINE]} | changes),
        encoding="utf-8",
    )
    return path


def test_loads_family_line_and_sourced_form(tmp_path: Path) -> None:
    data = read_jargon_dictionary(write(tmp_path / "dictionary.json"), CATALOG)

    (entry,) = data.entries
    assert (entry.form, entry.target.kind, entry.target.id) == ("мдаемон", "line", "mdaemon")
    assert (entry.kind, entry.language, entry.source, entry.match) == (
        "transliteration",
        "ru",
        "https://example.com/usage",
        "phrase",
    )
    (line,) = data.lines
    assert (line.name, line.scope, line.role, line.family_ids) == (
        "MDaemon",
        "mail",
        "server",
        (1, 2),
    )


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"version": True}, "Unsupported jargon dictionary version"),
        ({"entries": [ENTRY, ENTRY | {"form": "мДАЕМОН!"}]}, "Duplicate jargon form"),
        ({"entries": [ENTRY | {"target": {"kind": "sku", "id": "1"}}]}, "target kind"),
        ({"entries": [ENTRY | {"target": {"kind": "line", "id": "unknown"}}]}, "Unknown line"),
        ({"entries": [ENTRY | {"target": {"kind": "scope", "id": "unknown"}}]}, "Unknown scope"),
        ({"entries": [ENTRY | {"target": {"kind": "vendor", "id": "unknown"}}]}, "Unknown vendor"),
        ({"entries": [ENTRY | {"kind": "anything"}]}, "entry kind"),
        ({"entries": [ENTRY | {"language": "de"}]}, "language"),
        ({"entries": [ENTRY | {"match": "substring"}]}, "match"),
        ({"entries": [ENTRY | {"source": "file:///tmp/usage"}]}, "source"),
        ({"lines": [LINE | {"family_ids": [1, 3]}]}, "outside reviewed scope"),
        ({"lines": [LINE | {"family_ids": [1, 1]}]}, "Duplicate family"),
        ({"lines": [LINE | {"role": "client"}]}, "outside reviewed scope"),
    ],
)
def test_rejects_unverifiable_dictionary_data(
    tmp_path: Path, changes: dict[str, object], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        read_jargon_dictionary(write(tmp_path / "dictionary.json", **changes), CATALOG)
