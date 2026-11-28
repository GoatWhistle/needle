from dataclasses import replace

from tests.unit.domain.test_search_rules import catalog, family

from app.domain.assembly import assemble
from app.domain.category_offer import offer_serves_scope
from app.domain.category_scope import Capability, CategoryScope, ScopeMatch
from app.domain.intent import infer
from app.domain.search import Hit


def scope(id_: str, phrase: str, *members: tuple[int, str, bool]) -> CategoryScope:
    return CategoryScope(
        id_,
        (phrase,),
        (10,),
        False,
        tuple(
            Capability(fid, role, f"https://example.com/items/{fid}", role, domestic)
            for fid, role, domestic in members
        ),
    )


def test_role_evidence_injects_unretrieved_members_of_mixed_categories() -> None:
    data = replace(
        catalog(family(1, "Enterprise Firewall"), family(2, "Desk Shield")),
        scopes=(scope("endpoint", "защита компьютера", (2, "endpoint", False)),),
    )
    intent = infer("защита компьютера организации", data)
    plan = assemble(intent, [Hit(kind="family", id=1, score=1.0)], data)
    assert [r.id for r in plan.groups[0].families] == [2]
    assert plan.groups[0].families[0].verdict == "exact"


def test_two_equally_specific_scopes_form_two_groups() -> None:
    data = replace(
        catalog(family(1, "X Mail"), family(2, "X VPN")),
        scopes=(
            scope("mail", "переписка", (1, "server", False)),
            scope("vpn", "туннель", (2, "gateway", False)),
        ),
    )
    plan = assemble(infer("переписка и туннель", data), [], data)
    assert plan.ambiguous
    assert {g.label for g in plan.groups} == {"mail", "vpn"}


def test_domestic_replacement_excludes_source_and_unproved_origin() -> None:
    data = replace(
        catalog(
            family(1, "North Suite", vendor="north"),
            family(2, "Dawn", vendor="dawn"),
            family(3, "West", vendor="west"),
        ),
        scopes=(
            scope(
                "office",
                "пакет приложений",
                (1, "suite", False),
                (2, "suite", True),
                (3, "suite", False),
            ),
        ),
    )
    intent = infer("отечественный аналог North Suite", data)
    plan = assemble(intent, [], data)
    assert [r.id for r in plan.groups[0].families] == [2]
    assert plan.groups[0].families[0].verdict == "substitute"


def test_unavailable_scope_does_not_leak_into_neighboring_category() -> None:
    data = replace(
        catalog(family(1, "Книга", available=0), family(2, "Склад")),
        scopes=(scope("accounting", "бухучет", (1, "accounting", False)),),
    )
    plan = assemble(infer("бухучет отдела", data), [], data)
    assert plan.groups[0].shortfall == 4
    assert all(row.id != 2 for row in plan.groups[0].families)


def test_laser_printer_excludes_thermal_printer_and_consumables() -> None:
    data = catalog(
        family(1, "Лазерный принтер Luna", kind="hardware"),
        family(2, "Термопринтер", kind="hardware"),
        family(3, "Картридж для лазерного принтера", kind="hardware"),
    )
    data = replace(data, scopes=(scope("office", "пакет приложений"),))
    plan = assemble(infer("принтер лазерный", data), [], data)
    assert [r.id for r in plan.groups[0].families] == [1]


def test_scoped_sku_must_deliver_the_requested_vpn_role() -> None:
    match = ScopeMatch("vpn", "client", None, None, "client")
    assert offer_serves_scope(match, "Лицензия для клиентских решений", {"client", "server"})
    assert not offer_serves_scope(match, "Лицензия для серверных решений", {"client", "server"})
    assert not offer_serves_scope(match, "Лицензия VPN", {"client", "server"})
    assert not offer_serves_scope(match, "Генератор сертификатов VPN", {"client"})


def test_compact_supplier_and_workstation_role_require_a_reviewed_capability() -> None:
    data = replace(
        catalog(
            family(1, "Desk Shield", vendor="nordlab"), family(2, "Workstation", vendor="devices")
        ),
        scopes=(scope("endpoint", "защита рабочих станций", (1, "workstation", False)),),
    )
    result = infer("nord lab для рабочих компьютеров", data)
    assert result.vendor == "nordlab"
    assert [match.id for match in result.scopes] == ["endpoint"]
    assert [r.id for r in assemble(result, [], data).groups[0].families] == [1]


def test_compound_accounting_term_uses_the_same_approved_scope() -> None:
    data = replace(
        catalog(family(1, "Ledger")),
        scopes=(scope("accounting", "бухгалтерский учет", (1, "accounting", False)),),
    )
    assert [m.id for m in infer("ведение бухучета", data).scopes] == ["accounting"]
