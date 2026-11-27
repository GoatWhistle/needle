from dataclasses import replace

import pytest

from app.domain.normalization import normalize
from app.domain.search import SearchCatalog, SearchCategory, SearchFamily, Term
from app.repository.index.bm25 import Bm25Index
from app.repository.index.suggest import PrefixIndex
from app.repository.index.vector import FaissIndex
from app.usecase.dto import VectorRecord


def _normalize(text: str) -> str:
    return text.casefold().replace("licences", "license")


@pytest.fixture
def catalog() -> SearchCatalog:
    office = SearchFamily(
        id=1,
        name="Office License",
        vendor="soft",
        vendor_name="Soft",
        category_id=1,
        category="Productivity",
        product_type="software",
        description="For teams",
        variant_count=1,
        available_count=1,
        popularity=0.5,
        margin=0.5,
    )
    return SearchCatalog(
        families={
            1: office,
            2: replace(office, id=2, name="Cloud Workspace", vendor_name="Office"),
            3: replace(office, id=3, name="Office License Premium", available_count=0),
        },
        categories={
            1: SearchCategory(id=1, name="Productivity", parent_id=2),
            2: SearchCategory(id=2, name="Applications", parent_id=None),
        },
    )


def test_bm25_field_weight_and_raw_baseline(catalog: SearchCatalog) -> None:
    smart = Bm25Index(catalog, _normalize)
    baseline = Bm25Index(catalog, _normalize, baseline=True)

    assert smart.search("office licences", 1)[0].id == 1
    assert smart.search("unknown", 20) == []
    assert smart.search("office", 0) == []
    assert [hit.kind for hit in smart.search("productivity", 1)] == ["category"]
    assert [hit.id for hit in baseline.search("office", 20)] == [1, 3]
    assert baseline.search("licences", 20) == []


def test_term_reload_changes_both_indexes(catalog: SearchCatalog) -> None:
    smart = Bm25Index(catalog, _normalize)
    baseline = Bm25Index(catalog, _normalize, baseline=True)
    suggest = PrefixIndex(catalog, _normalize)
    terms = [
        Term(normalized="desk suite", surface="табличный редактор", kind="family", target="1"),
        Term(normalized="business tools", kind="category", target="2"),
        Term(normalized="publisher", kind="vendor", target="soft"),
    ]

    assert smart.search("desk suite", 10) == []
    smart.replace_terms(terms)
    baseline.replace_terms(terms)
    suggest.replace_terms(terms)
    assert [hit.id for hit in smart.search("buy desk suite online", 10)] == [1]
    assert [(hit.kind, hit.id) for hit in smart.search("business tools", 10)] == [("category", 2)]
    assert [hit.id for hit in smart.search("publisher", 10)] == [1, 2, 3]
    assert baseline.search("desk suite", 10) == []
    assert suggest.families("desk s", 10) == [1]
    assert suggest.families("business to", 10) == [1, 2]
    assert suggest.families("таблич", 10) == [1]
    assert suggest.families("publi", 10) == [1, 2]
    smart.replace_terms(())
    suggest.replace_terms(())
    assert smart.search("desk suite", 10) == []
    assert suggest.families("desk s", 10) == []


def test_suggestions_find_partial_terms_and_transpositions(catalog: SearchCatalog) -> None:
    suggest = PrefixIndex(catalog, _normalize)

    assert suggest.families("offi", 3) == [1, 2]
    assert suggest.families("wokr", 3) == [2]
    assert suggest.families("workps", 3) == [2]
    assert suggest.families("produc", 3) == [1, 2]
    assert suggest.families("Office License Premium", 3) == [3]
    assert suggest.families(" ", 3) == []


def test_faiss_cosine_ties_and_target_ids() -> None:
    index = FaissIndex(
        [
            VectorRecord(family_id=7, category_id=None, model="test", vector=[8, 0]),
            VectorRecord(family_id=3, category_id=None, model="test", vector=[0, 5]),
            VectorRecord(family_id=None, category_id=7, model="test", vector=[1, 0]),
        ]
    )
    hits = index.search([2, 0], 10)

    assert [(hit.kind, hit.id, hit.score) for hit in hits] == [
        ("category", 7, 1.0),
        ("family", 7, 1.0),
        ("family", 3, 0.0),
    ]
    assert index.search([2, 0], 1) == hits[:1]
    assert index.search([0, 0], 10) == []


def test_empty_indexes() -> None:
    catalog = SearchCatalog(families={}, categories={})

    assert Bm25Index(catalog, _normalize).search("office", 10) == []
    assert Bm25Index(catalog, _normalize, baseline=True).search("office", 10) == []
    assert FaissIndex([]).search([1.0], 10) == []
    assert PrefixIndex(catalog, _normalize).families("office", 10) == []


@pytest.mark.parametrize(
    ("prefix", "expected"),
    [
        ("касп", 1),
        ("каспер", 1),
        ("астр", 2),
        ("крипт", 3),
        ("автока", 4),
        ("rfcg", 1),
        ("энид", 5),
        ("автокад", 4),
    ],
)
def test_brand_prefix_excludes_unrelated_families(
    catalog: SearchCatalog, prefix: str, expected: int
) -> None:

    base = catalog.families[1]
    families = [
        ("Endpoint Security", "Kaspersky"),
        ("Astra Linux", "Astra"),
        ("КриптоПро CSP", "КриптоПро"),
        ("Autodesk AutoCAD", "Autodesk"),
        ("AnyDesk", "AnyDesk"),
        ("АвтоКаталог", "Other"),
        ("Касса", "Other"),
        ("Астрология", "Other"),
        ("ModPlus AutoCAD", "ModPlus"),
    ]
    catalog = replace(
        catalog,
        families={
            i: replace(
                base,
                id=i,
                name=name,
                vendor=vendor.lower(),
                vendor_name=vendor,
                available_count=int(i != 4),
            )
            for i, (name, vendor) in enumerate(families, 1)
        },
    )
    assert PrefixIndex(catalog, normalize).families(prefix, 5) == [expected]


def test_vendor_prefix_prefers_named_products_before_other_lines(catalog: SearchCatalog) -> None:
    base = catalog.families[1]
    families = {
        i: replace(
            base,
            id=i,
            name=name,
            vendor="astralinux",
            vendor_name="Группа Астра",
            popularity=popularity,
        )
        for i, name, popularity in [(1, "GitFlic", 1.0), (2, "Astra Linux", 0.1)]
    }
    index = PrefixIndex(replace(catalog, families=families), normalize)
    assert index.families("астр", 5) == [2, 1]
