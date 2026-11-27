from dataclasses import replace

from tests.unit.domain.test_search_rules import catalog, family

from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.search import SearchFamily


def card(i: int, name: str, vendor: str, category: str, kind: str = "software") -> SearchFamily:
    return replace(family(i, name, vendor=vendor, kind=kind), category=category)


def test_vendor_business_prioritizes_three_distinct_product_lines() -> None:
    data = catalog(
        *(
            card(i, name, "kaspersky", category)
            for i, (name, category) in enumerate(
                [
                    ("Kaspersky Password Manager", "Программы для защиты информации"),
                    ("Kaspersky Small Office Security", "Антивирусы для организаций"),
                    ("Kaspersky Endpoint Security Cloud", "Антивирусы для организаций"),
                    ("Kaspersky Total Security для бизнеса", "Антивирусы для организаций"),
                    ("Kaspersky Small Office Security по подписке", "Антивирусы для организаций"),
                ],
                1,
            )
        )
    )
    group = assemble(infer("касперский для бизнеса", data), [], data).groups[0]
    assert [r.id for r in group.families[:3]] == [2, 3, 4]


def test_office_laptops_reject_gaming_and_accessories() -> None:
    data = catalog(
        card(1, "Gigabyte Gaming A16", "gigabyte", "Ноутбуки", "hardware"),
        card(2, "Lenovo ThinkBook 14", "lenovo", "Ноутбуки", "hardware"),
        card(3, "Чехол для ThinkBook", "lenovo", "Сумки для ноутбуков", "hardware"),
        card(4, "HP ProBook", "hp", "Ноутбуки", "hardware"),
    )
    group = assemble(infer("ноутбук для бухгалтера", data), [], data).groups[0]
    assert {r.id for r in group.families} == {2, 4}


def test_one_c_fallback_exposes_ecosystem_without_inventing_supplier() -> None:
    data = catalog(
        card(1, "1С: TMS Логистика", "itob", "Автоматизация"),
        card(2, "1С-Битрикс: Управление сайтом", "bitrix", "Сайты"),
        card(3, "Generic Suite", "itob", "Автоматизация"),
    )
    group = assemble(infer("1с бухгалтерия", data), [], data).groups[0]
    assert group.vendor_fallback and group.vendor_fallback.name == "1С"
    assert group.vendor_fallback.scope == "ecosystem"
    assert {r.id for r in group.families} == {1, 2}


def test_available_named_meeting_product_keeps_first_place_and_gets_same_task_fill() -> None:
    data = catalog(
        card(1, "МТС Линк Про", "mts", "Видеоконференции"),
        card(2, "TrueConf Server", "trueconf", "Видеосвязь"),
        card(3, "Контур.Толк", "kontur", "Вебинары"),
        card(4, "Zoom Meetings", "zoom", "Общение"),
        card(5, "Mouse", "accessories", "Оборудование", "hardware"),
    )
    group = assemble(infer("МТС Линк Про", data), [], data).groups[0]
    assert group.families[0].id == 1
    assert {r.id for r in group.families} == {1, 2, 3, 4}


def test_replacement_supplier_cap_includes_the_highest_scored_supplier() -> None:
    data = catalog(
        card(1, "Microsoft Office", "microsoft", "Офис"),
        *(card(i, f"Яндекс 360 {i}", "yandex", "Офис") for i in range(2, 7)),
        card(7, "OfficeSuite", "vendor2", "Офис"),
        card(8, "Р7 Офис", "vendor3", "Офис"),
    )
    group = assemble(infer("замена microsoft office", data), [], data).groups[0]
    vendors = [data.families[r.id].vendor for r in group.families]
    assert len(vendors) == 4 and vendors.count("yandex") == 2 and "microsoft" not in vendors


def test_family_phrase_disambiguates_spelling_and_transliteration() -> None:
    data = catalog(
        *(
            card(i, name, "v", "Софт")
            for i, name in enumerate(
                ["Linx utility", "Astra Linux Special Edition", "Альфа", "ALD Pro", "Видео Про"], 1
            )
        )
    )
    assert infer("astra linxu", data).family_id == 2
    assert infer("альд про", data).family_id == 4
    assert infer("Видео Про", data).family_id == 5


def test_unknown_vendor_product_shows_available_supplier_catalog_with_label() -> None:
    data = catalog(
        card(1, "Acme Editor", "acme", "Софт"), card(2, "Another editor", "other", "Софт")
    )
    group = assemble(infer("acme unknownproduct", data), [], data).groups[0]
    assert group.vendor_fallback and group.vendor_fallback.scope == "vendor"
    assert [r.id for r in group.families] == [1]
