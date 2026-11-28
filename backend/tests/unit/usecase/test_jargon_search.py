import asyncio
from dataclasses import replace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from tests.unit.domain.test_category_scope import scope
from tests.unit.domain.test_search_rules import catalog, family
from tests.unit.usecase.test_merchandising import offer

from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.jargon import JargonDictionary, JargonEntry, JargonTarget, ProductLine
from app.repository.memory.uow import MemoryStore
from app.usecase.search import Search

SOURCE = "https://example.com/evidence"
FULL = {"Тип лицензии": ["Полная версия"]}


def engine(accounting: str = "unpriced") -> Search:
    catalog_data = replace(
        catalog(
            family(1, "MDaemon", "mdaemon"),
            family(2, "MDaemon Server", "mdaemon"),
            family(3, "Tegu", "tegu"),
            family(4, "BatPost", "batpost"),
            family(5, "MDaemon Connector", "mdaemon"),
            family(6, "Hosted Mail", "host"),
            family(7, "Housing Accountant", "accountant", available=int(accounting == "priced")),
            family(8, "Stockroom", "warehouse"),
        ),
        scopes=(
            scope(
                "mail",
                "mail server",
                (1, "server", False),
                (2, "server", False),
                (3, "server", True),
                (4, "server", True),
                (6, "hosted", False),
            ),
            scope("accounting", "accounting software", (7, "housing", True)),
        ),
        jargon=JargonDictionary(
            entries=(
                JargonEntry(
                    "мдаемон",
                    JargonTarget("line", "mdaemon"),
                    "transliteration",
                    "ru",
                    SOURCE,
                    "phrase",
                ),
                JargonEntry(
                    "1с", JargonTarget("line", "ledger"), "abbreviation", "ru", SOURCE, "standalone"
                ),
            ),
            lines=(
                ProductLine("mdaemon", "MDaemon", "mail", "server", (1, 2), SOURCE),
                ProductLine("ledger", "1С:Бухгалтерия", "accounting", None, (), SOURCE),
            ),
        ),
    )
    store = MemoryStore()
    offers = [
        offer(1, 1, FULL, name="MDaemon на 25 пользователей"),
        offer(2, 1, FULL, name="MDaemon Server на 25 пользователей"),
        offer(3, 1, FULL, name="Tegu на 10 пользователей"),
        offer(3, 2, FULL, name="Tegu на 50 пользователей"),
        offer(4, 1, FULL, name="BatPost на 50 пользователей"),
        offer(5, 1, FULL, name="MDaemon Connector на 100 пользователей"),
        offer(6, 1, FULL, name="Hosted Mail на 100 пользователей"),
        offer(8, 1, FULL, name="Stockroom"),
    ]
    if accounting != "none":
        offers.append(offer(7, 1, FULL, price=100 if accounting == "priced" else 0))
    store.state.catalog.positions = {p.id: p for p in offers}
    index = Mock()
    index.search.return_value = []
    encoder = AsyncMock()
    encoder.embed_queries.return_value = [[1.0]]
    return Search(
        catalog_data, index, index, index, index, encoder, store.transaction, infer, assemble
    )


def test_mail_line_fills_after_verifying_each_license_and_preserves_roles() -> None:
    result = asyncio.run(engine().execute("мдаемон на 25 пользователей", uuid4(), log=False))
    cards = result.groups[0].products

    assert [(p.family_id, p.role) for p in cards[:2]] == [(1, "exact"), (2, "exact")]
    assert {(p.family_id, p.role) for p in cards[2:]} == {(3, "replacement"), (4, "replacement")}
    assert next(p for p in cards if p.family_id == 3).position_id == 32
    assert result.available_count == 4
    assert result.absence is None
    assert result.trace["model_calls"] == 0


@pytest.mark.parametrize(
    ("stock", "roles"), [("unpriced", ["unpriced"]), ("priced", ["replacement"]), ("none", [])]
)
@pytest.mark.parametrize("query", ["1с", "1С:Бухгалтерия"])
def test_missing_accounting_line_keeps_absence_and_shows_only_profile_solutions(
    stock: str, roles: list[str], query: str
) -> None:
    result = asyncio.run(engine(stock).execute(query, uuid4(), log=False))
    cards = [p for group in result.groups for p in group.products]

    assert result.absence is not None
    assert (result.absence.kind, result.absence.name) == ("absent", "1С:Бухгалтерия")
    assert [p.role for p in cards] == roles
    assert all(p.family_id == 7 for p in cards)
    assert result.available_count == int(stock == "priced")
