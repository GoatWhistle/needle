from dataclasses import dataclass, replace

import pytest

from app.domain.ambiguity import entropy
from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.lexicon import lookup
from app.domain.normalization import normalize
from app.domain.search import Hit, Intent, SearchCatalog, SearchCategory, SearchFamily, Term


def family(
    fid: int,
    name: str,
    vendor: str = "acme",
    category: int = 10,
    kind: str = "software",
    available: int = 1,
    description: str = "",
) -> SearchFamily:
    return SearchFamily(
        id=fid,
        name=name,
        vendor=vendor,
        vendor_name=vendor,
        category_id=category,
        category="Лицензии" if category == 10 else "Оборудование",
        product_type=kind,
        description=description,
        variant_count=1,
        available_count=available,
        popularity=float(fid % 2),
        margin=float(fid % 2),
    )


def catalog(*items: SearchFamily, terms: tuple[Term, ...] = ()) -> SearchCatalog:
    categories = {
        f.category_id: SearchCategory(id=f.category_id, name=f.category, parent_id=None)
        for f in items
    }
    return SearchCatalog({f.id: f for f in items}, categories, {t.normalized: t for t in terms})


@pytest.mark.parametrize("query", ["астры линукс", "fcnhf kbyerc", "astra linuks", "astra linxu"])
def test_brand_variants_find_the_family(query: str) -> None:
    data = catalog(family(20, "Astra Linux Special Edition"))
    assert infer(query, data).family_id == 20


def test_edition_tokens_and_license_duration_survive_normalization() -> None:
    data = catalog(family(20, "Astra Linux Special Edition"))
    intent = infer("Астра Линукс Воронеж на 12 месяцев", data)
    assert intent.family_id == 20
    assert {"воронеж", "12", "мес"}.issubset(intent.attributes)
    assert normalize("Принтеры 5.1") != normalize("Принтер 51")


def test_version_is_required_when_explicit() -> None:
    data = catalog(family(31, "Runner 12.5"), family(32, "Runner 11.5"))
    assert infer("Runner 11.5", data).family_id == 32
    assert infer("Runner 99.5", data).family_id is None


def test_lexicon_does_not_merge_conflicting_lemmatized_aliases() -> None:
    data = catalog(
        terms=(
            Term(normalized="принтеры", kind="category", target="10"),
            Term(normalized="принтер", kind="family", target="2"),
        )
    )
    assert "принтер" not in lookup(data).terms


def test_priced_functional_replacement_precedes_unavailable_exact() -> None:
    data = catalog(
        family(1, "Acme Suite", available=0),
        family(2, "Acme Suite SMB"),
        family(3, "Other Pro", vendor="other"),
        family(4, "Other Lite", vendor="other"),
        family(5, "Other Free", vendor="other"),
        family(6, "Unrelated", category=20),
    )
    intent = Intent(normalized="acme suite", family_id=1, category_id=10, vendor="acme")
    group = assemble(intent, [], data).groups[0]
    assert [(r.id, r.verdict) for r in group.families] == [(2, "substitute")]
    assert group.shortfall == 3


def test_entropy_separates_server_types_with_disjoint_available_groups() -> None:
    data = catalog(
        *(family(i, f"Сервер Acme {i}", vendor=f"vendor-{i % 3}") for i in range(1, 5)),
        *(
            family(i, f"Сервер Tower {i}", vendor=f"vendor-{i % 3}", category=20, kind="hardware")
            for i in range(5, 9)
        ),
    )
    result = assemble(infer("серверы", data), [], data)
    assert entropy([1, 1]) == pytest.approx(1.0)
    assert result.ambiguous
    assert [(g.label, g.shortfall) for g in result.groups] == [("hardware", 0), ("software", 0)]


@dataclass(frozen=True, slots=True, kw_only=True)
class ScoredHit(Hit):
    semantic: float
    lexical: float


def test_descriptive_paraphrase_can_retrieve_without_shared_title_tokens() -> None:
    data = catalog(
        family(1, "Chronicle Vault", description="Архивирование и восстановление данных"),
        family(2, "PaperDesk", description="Графический редактор"),
    )
    intent = Intent(normalized="вернуть утраченный файл")
    hits: list[Hit] = [
        ScoredHit(kind="family", id=1, score=0.032, semantic=0.71, lexical=0),
        ScoredHit(kind="family", id=2, score=0.016, semantic=0.36, lexical=0),
    ]
    group = assemble(intent, hits, data).groups[0]
    assert [(r.id, r.verdict) for r in group.families] == [(1, "substitute")]
    assert group.shortfall == 3


def test_absent_query_stays_empty_despite_weak_retrieval() -> None:
    data = catalog(family(1, "Chronicle Vault"))
    hits: list[Hit] = [ScoredHit(kind="family", id=1, score=0.016, semantic=0.27, lexical=0)]
    group = assemble(infer("Chromatography Spectrometer", data), hits, data).groups[0]
    assert not group.families
    assert group.shortfall == 4


def test_unavailable_editor_finds_cross_brand_photo_editors_in_same_leaf() -> None:
    photo = "Программы для обработки цифрового фото"
    items = [
        family(1, "Adobe Photoshop Elements", vendor="adobe", available=0),
        family(2, "Cyberlink PhotoDirector 365", vendor="cyberlink"),
        family(3, "ФотоМАСТЕР", vendor="ams"),
        family(4, "Adobe Photoshop Plug-ins", vendor="digital"),
        family(5, "Другой продукт", description="Тип лицензии: полная версия"),
        family(6, "Image Studio", description="Редактор фотографий"),
    ]
    data = catalog(*(replace(f, category=photo) for f in items))
    intent = Intent(
        normalized="adobe photoshop elements", family_id=1, category_id=10, vendor="adobe"
    )
    group = assemble(intent, [], data).groups[0]
    assert {r.id for r in group.families} == {2, 3, 6}
    assert {r.verdict for r in group.families} == {"substitute"}
    assert group.shortfall == 1


def test_short_product_query_uses_function_of_resolved_catalog_family() -> None:
    data = catalog(
        family(1, "Acme Shield Endpoint Protection"),
        family(2, "Vendor Endpoint Security", vendor="vendor"),
        family(3, "Vendor Mail Security", vendor="vendor"),
        family(4, "Endpoint Security Plug-in"),
    )
    intent = Intent(normalized="shield", family_id=1, category_id=10, vendor="acme")
    assert [(r.id, r.verdict) for r in assemble(intent, [], data).groups[0].families] == [
        (1, "exact"),
        (2, "substitute"),
    ]


def test_invented_edition_uses_confirmed_line_only_as_replacements() -> None:
    data = catalog(
        family(1, "Vault Archive"),
        family(2, "Vault Archive Plus"),
        family(3, "Standalone Editor"),
        terms=(Term(normalized="vault archive", kind="family", target="1"),),
    )
    query = "Vault Archive Lunar 2099"
    results = assemble(infer(query, data), [], data).groups[0]
    assert {r.id for r in results.families} == {1, 2}
    assert all(r.verdict == "substitute" for r in results.families)


def test_unrecognized_product_at_known_vendor_offers_its_catalog_as_replacements() -> None:
    data = catalog(
        family(1, "Vault Archive"),
        family(2, "Data Restore"),
        family(3, "Unrelated", vendor="another"),
        terms=(Term(normalized="acme", kind="vendor", target="acme"),),
    )
    query = "Acme HyperPower 701X"
    results = assemble(infer(query, data), [], data).groups[0]
    assert {r.id for r in results.families} == {1, 2}
    assert all(r.verdict == "substitute" for r in results.families)


def test_matching_vendor_words_do_not_turn_distinct_lines_into_replacements() -> None:
    data = catalog(
        *(
            replace(family(i, name, vendor="acme-systems"), vendor_name="Acme Systems")
            for i, name in enumerate(["Acme Systems Vault", "Acme Systems Mail Gateway"], 1)
        )
    )
    intent = Intent(normalized="vault", family_id=1, category_id=10, vendor="acme-systems")
    assert [r.id for r in assemble(intent, [], data).groups[0].families] == [1]


def test_cross_category_scanners_do_not_admit_hardware_or_an_unrelated_scanner() -> None:
    data = catalog(
        family(1, "Network Vulnerability Scanner"),
        family(2, "Acme Vulnerability Scanner", category=20),
        family(3, "Scanner Calibration Tool", category=20),
        family(4, "Network Vulnerability Scanner", category=20, kind="hardware"),
    )
    intent = Intent(normalized="scanner", family_id=1, category_id=10)
    assert [r.id for r in assemble(intent, [], data).groups[0].families] == [1, 2]
