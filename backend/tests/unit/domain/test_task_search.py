from dataclasses import replace

from tests.unit.domain.test_search_rules import catalog, family

from app.domain.assembly import assemble
from app.domain.intent import infer


def test_named_cad_excludes_addons_and_finds_standalone_cross_category_replacements() -> None:
    data = catalog(
        family(1, "Autodesk AutoCAD", available=0, vendor="autodesk"),
        family(2, "nanoCAD Platform", category=20, vendor="nanosoft"),
        family(3, "КОМПАС-3D", category=20, vendor="ascon"),
        family(4, "ModPlus AutoCAD", vendor="modplus"),
        family(5, "Autodesk AutoCAD LT", vendor="autodesk"),
    )
    intent = infer("автокад", data)
    assert intent.family_id == 1
    plain = assemble(intent, [], data)
    assert plain.requested_family_id == 1
    assert {result.id for result in plain.groups[0].families} == {2, 3, 5}
    replacing = assemble(infer("чем заменить автокад", data), [], data)
    assert replacing.requested_family_id == 1
    assert replacing.explicit_replacement
    assert {result.id for result in replacing.groups[0].families} == {2, 3}


def test_explicit_office_replacement_excludes_source_vendor_and_linked_addon() -> None:
    data = catalog(
        family(1, "Microsoft Office 2024", vendor="microsoft"),
        family(2, "Microsoft 365", vendor="microsoft"),
        family(3, "Р7-Офис", category=20, vendor="r7"),
        family(4, "МойОфис", category=20, vendor="myoffice"),
        family(5, "OfficeSuite для семьи", category=20, vendor="mobisystems"),
        family(6, "МойОфис Плагин", category=20, vendor="myoffice"),
    )
    intent = infer("российский аналог microsoft office", data)
    result = assemble(intent, [], data)
    assert result.explicit_replacement
    assert result.requested_family_id == 1
    assert {product.id for product in result.groups[0].families} == {3, 4, 5}


def test_task_queries_require_catalogue_evidence_of_the_requested_function() -> None:
    scanner = replace(family(1, "Avision FB5100"), product_type="hardware")
    data = catalog(
        scanner,
        family(2, "Эшелон СКАНЕР-ВС", category=20, vendor="echelon"),
        family(3, "AnyDesk", vendor="anydesk"),
        family(4, "Ассистент", vendor="assistent"),
        family(5, "Digt КриптоАРМ", vendor="digt"),
        family(6, "VentaFax На подпись!", vendor="venta"),
    )
    for query, expected in [
        ("сканер уязвимостей", {2}),
        ("удалённый доступ к компьютеру", {3, 4}),
        ("электронная подпись", {5}),
    ]:
        articles = assemble(infer(query, data), [], data).groups[0].families
        assert {article.id for article in articles} == expected
        assert all(article.verdict == "exact" for article in articles)
