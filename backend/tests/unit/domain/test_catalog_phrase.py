from dataclasses import replace

import pytest
from tests.unit.domain.test_search_rules import catalog, family

from app.domain.catalog_phrase import named_catalog_phrase
from app.domain.search import SearchCatalog


@pytest.fixture
def inventory() -> SearchCatalog:
    return catalog(
        replace(family(1, "Acme Horizon Pro"), vendor_name="Acme Research"),
        replace(family(2, "Acme Horizon Pro 12.5"), vendor_name="Acme Research"),
        family(3, "Nova Optimum", vendor="nova"),
        family(4, "Atlas Studio", vendor="atlas-one"),
        family(5, "Atlas Studio", vendor="atlas-two"),
        family(6, "Почта", vendor="mail"),
        family(7, "Office Suite", vendor="office"),
    )


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("купить Acme Horizon-Pro 12.5 для команды поддержки", (2, "acme")),
        ("Acme Horizon Pro для отдела", (1, "acme")),
        ("Acme Horizon Pro версии 12.5 для отдела", (2, "acme")),
        ("нужно Acme Research для отдела", (None, "acme")),
        ("для техподдержки нова оптимум нужен", (3, "nova")),
        ("Atlas Studio для дизайнеров", (None, None)),
        ("купить почту для фирмы", (None, None)),
        ("почта для фирмы", (None, None)),
        ("office для школы", (None, None)),
        ("Acme Horizon Pro 99.5 для офиса", (None, "acme")),
        ("Nova для отдела Optimum", (None, "nova")),
    ],
)
def test_identifies_only_contiguous_catalog_phrases(
    query: str, expected: tuple[int | None, str | None], inventory: SearchCatalog
) -> None:
    assert named_catalog_phrase(query, inventory) == expected


def test_shorter_prefix_cannot_hide_an_unknown_explicit_version() -> None:
    inventory = catalog(family(1, "Acme Horizon Pro 12.5"))
    assert named_catalog_phrase("Acme Horizon Pro 99.5", inventory) == (None, "acme")
