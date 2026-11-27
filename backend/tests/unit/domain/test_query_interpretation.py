from dataclasses import replace

import pytest
from tests.unit.domain.test_search_rules import catalog, family

from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.search import SearchCategory


@pytest.mark.parametrize(
    ("name", "query"),
    [
        ("Astra Linux", "фыекф дштгч"),
        ("Astra Linux", "фыекф Linux"),
        ("MaxPatrol Endpoint Protection Platform", "ьфчзфекщд узз"),
        ("КриптоПро CSP", "rhbgnj ghj csp"),
        ("Kaspersky Small Office Security", "rfcgthcrbq cvjkk jabc ctrm.hbnb"),
        ("МТС Линк", "vnc kbyr"),
        ("VNC Viewer", "vnc viewer"),
    ],
)
def test_layout_repair_uses_catalog_words_and_preserves_valid_names(name: str, query: str) -> None:
    data = catalog(family(1, name), family(2, "VNC Connect"))
    assert infer(query, data).family_id == 1


@pytest.mark.parametrize(
    ("query", "groups"),
    [
        (
            "сервер",
            [
                ("Rack-серверы", "Rack сервер"),
                ("Российские операционные системы (Импортозамещение)", "Сервер ОС"),
            ],
        ),
        (
            "облако",
            [
                ("Российская виртуализация (Импортозамещение)", "Cloud Platform"),
                ("Программное обеспечение для резервного копирования", "Cloud Backup"),
                ("Антивирусы для организаций", "Cloud Security"),
            ],
        ),
    ],
)
def test_clarifications_resolve_real_category_ids_and_evidence(
    query: str, groups: list[tuple[str, str]]
) -> None:
    data = catalog(
        *(
            replace(
                family(i, title, category=i, kind="hardware" if "Rack" in name else "software"),
                category=name,
            )
            for i, (name, title) in enumerate(groups, 10)
        )
    )
    data.categories[99] = SearchCategory(id=99, name="Остальное", parent_id=None)
    data.families[100] = replace(data.families[10], id=100, name="Нерелевантная лицензия")
    data.families[101] = replace(data.families[10], id=101, name="Лицензия Server Cloud CAL")
    planned = assemble(infer(query, data), [], data)
    assert planned.ambiguous
    assert [(g.category_id, [f.id for f in g.families]) for g in planned.groups] == [
        (i, [i]) for i in data.categories if i != 99
    ]


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("rfcgthcrbq", ("касперский", "layout")),
        ("фыекф Linux", ("astra linux", "layout")),
        ("астра линукс", ("astra linux", "transliteration")),
        ("астра для серверов", ("astra для серверов", "transliteration")),
        ("Astra Linxu", ("astra linux", "spelling")),
        ("  Astra   LINUX ", None),
        ("для серверов", None),
    ],
)
def test_correction_reports_the_applied_change(
    typed: str, expected: tuple[str, str] | None
) -> None:
    data = catalog(family(1, "Kaspersky"), family(2, "Astra Linux"), family(3, "Сервер"))
    value = infer(typed, data).corrected_query
    assert ((value.text, value.kind) if value else None) == expected


def test_unknown_cyrillic_term_transliterates_then_corrects_in_latin_catalogue() -> None:
    parsed = infer("брикскад", catalog(family(10, "BricsCAD")))
    assert parsed.normalized == "bricscad"
    assert parsed.family_id == 10
    assert parsed.corrected_query and parsed.corrected_query.kind == "transliteration"
