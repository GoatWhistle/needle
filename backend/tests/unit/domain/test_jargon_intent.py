from dataclasses import replace

import pytest
from tests.unit.domain.test_category_scope import scope
from tests.unit.domain.test_search_rules import catalog, family

from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.jargon import (
    JargonDictionary,
    JargonEntry,
    JargonKind,
    JargonTarget,
    MatchMode,
    ProductLine,
)
from app.domain.search import Hit

SOURCE = "https://example.com/evidence"


def entry(
    form: str,
    scope_id: str,
    *,
    match: MatchMode = "standalone",
    kind: JargonKind = "slang",
) -> JargonEntry:
    return JargonEntry(form, JargonTarget("scope", scope_id), kind, "ru", SOURCE, match)


CATALOG = replace(
    catalog(
        family(1, "Windows 11 Home", "microsoft"),
        family(2, "РЕД ОС", "redsoft"),
        family(3, "Плеер для Windows", "player"),
        family(4, "North Office Suite", "north"),
        family(5, "Office Kit", "officekit", kind="hardware"),
        family(6, "North Antivirus", "north"),
        family(7, "РЕД База Данных", "redsoft"),
        family(8, "РЕД Виртуализация", "redsoft"),
    ),
    scopes=(
        scope(
            "operating_systems", "операционная система", (1, "desktop", False), (2, "desktop", True)
        ),
        scope("office", "офисный пакет", (4, "suite", False)),
        scope("endpoint", "антивирус", (6, "workstation", False)),
        scope("databases", "база данных", (7, "dbms", True)),
        scope("virtualization", "платформа виртуализации", (8, "platform", True)),
    ),
    jargon=JargonDictionary(
        entries=(
            entry("винда", "operating_systems"),
            entry("офис", "office"),
            entry("субд", "databases", kind="abbreviation"),
            entry("гипервизор", "virtualization"),
            entry("открыть docx", "office", match="phrase", kind="task_phrase"),
            JargonEntry(
                "1с", JargonTarget("line", "ledger"), "abbreviation", "ru", SOURCE, "standalone"
            ),
        ),
        lines=(ProductLine("ledger", "1С:Бухгалтерия", "accounting", None, (), SOURCE),),
    ),
)


@pytest.mark.parametrize(
    ("query", "expected_scope", "incidental", "eligible"),
    [
        ("купить винда", "operating_systems", 3, {1, 2}),
        ("офис", "office", 5, {4}),
        ("СУБД", "databases", 2, {7}),
        ("гипервизор", "virtualization", 7, {8}),
        ("чем открыть docx", "office", 5, {4}),
    ],
)
def test_dictionary_scope_beats_incidental_names(
    query: str, expected_scope: str, incidental: int, eligible: set[int]
) -> None:
    intent = infer(query, CATALOG)
    assert [match.id for match in intent.scopes] == [expected_scope]
    assert intent.family_id is None
    plan = assemble(intent, [Hit(kind="family", id=incidental, score=100)], CATALOG)
    assert {result.id for result in plan.groups[0].families} == eligible


@pytest.mark.parametrize("query", ["антивирус для винды", "антивирус для офиса"])
def test_category_word_in_a_modifier_does_not_take_over_the_query(query: str) -> None:
    assert [match.id for match in infer(query, CATALOG).scopes] == ["endpoint"]


@pytest.mark.parametrize("query", ["удалёнка", "виртуалка"])
def test_ambiguous_colloquial_input_stays_in_general_search(query: str) -> None:
    assert not infer(query, CATALOG).scopes


@pytest.mark.parametrize(
    ("query", "term", "scope_id"),
    [
        ("офис под линукс", "офис", "office"),
        ("офис для линукса", "офис", "office"),
        ("офис linux", "офис", "office"),
        ("винда под линукс", "винда", "operating_systems"),
        ("1с под линукс", "1с", "accounting"),
    ],
)
def test_platform_phrase_preserves_recognized_content(
    query: str, term: str, scope_id: str | None
) -> None:
    intent = infer(query, CATALOG)
    assert term in intent.normalized.split()
    assert intent.platform == "linux"
    assert "linux" in intent.normalized.split()
    assert "под" not in intent.normalized.split()
    assert not intent.corrected_query or intent.corrected_query.kind != "transliteration"
    if scope_id:
        assert [match.id for match in intent.scopes] == [scope_id]
