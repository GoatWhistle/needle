import gzip
import json
from pathlib import Path
from xml.etree.ElementTree import iterparse

import pytest

from app.adapter.intent.license import decode_license_constraints
from app.domain.inference import JsonSchema
from app.domain.license_constraints import check_license, parse_constraints

BACKEND = Path(__file__).resolve().parents[3]


def test_frozen_contract_checks_the_cited_offer_against_raw_catalog_facts() -> None:
    cases = json.loads((BACKEND / "benchmarks" / "sku-contract-v1.json").read_text())["cases"]
    offers = {case["position_id"] for case in cases}
    raw: dict[int, tuple[str, dict[str, list[str]]]] = {}
    with gzip.open(BACKEND / "data" / "feed" / "catalog.xml.gz") as feed:
        for _, element in iterparse(feed, events=("end",)):
            if element.tag != "offer":
                continue
            id_ = int(element.attrib["id"])
            if id_ in offers:
                attributes: dict[str, list[str]] = {}
                for field in element.findall("param"):
                    attributes.setdefault(field.attrib["name"], []).append(field.text or "")
                raw[id_] = (element.findtext("name") or "", attributes)
            element.clear()
    for case in cases:
        constraints = parse_constraints(case["query"]).for_software()
        assert [p.mode for p in constraints.purchase] == [case["purchase"]], case["id"]
        assert [(c.minimum, c.unit) for c in constraints.capacity] == (
            [] if case["minimum"] is None else [(case["minimum"], case["unit"])]
        ), case["id"]
        states = {c.state for c in check_license(constraints, *raw[case["position_id"]])}
        outcome = (
            "mismatch" if "mismatch" in states else "unknown" if "unknown" in states else "verified"
        )
        assert outcome == case["expected"], case["id"]


def test_numbers_without_capacity_units_remain_search_terms() -> None:
    query = "Foo версия 10 на 1 год"
    parsed = parse_constraints(query)
    assert not parsed.explicit
    assert parsed.retrieval_query(query) == query


def test_conflicting_sources_and_unbundled_capacity_are_unknown() -> None:
    rules = parse_constraints("Foo на 10 пользователей").for_software()
    checks = check_license(
        rules,
        "Foo продление",
        {
            "Тип лицензии": ["Базовая"],
            "К-во пользователей до": ["100"],
        },
    )
    assert [check.state for check in checks] == ["unknown", "unknown"]


def test_model_output_requires_literal_evidence_and_matching_units() -> None:
    query = "Foo продление на 10 ПК"
    output: JsonSchema = {
        "purchase": [{"mode": "renewal", "source": "продление"}],
        "capacity": [{"minimum": 10, "unit": "device", "source": "на 10 ПК"}],
    }
    assert decode_license_constraints(query, output) == parse_constraints(query)
    output["capacity"][0]["unit"] = "user"
    with pytest.raises(ValueError, match="Ungrounded"):
        decode_license_constraints(query, output)


@pytest.mark.parametrize(
    "query",
    [
        "программа для техподдержки",
        "нужен софт для технической поддержки пользователей",
        "buy remote desktop for support agents",
    ],
)
def test_support_operator_purpose_stays_in_retrieval_query(query: str) -> None:
    constraints = parse_constraints(query)
    assert not constraints.explicit
    assert constraints.retrieval_query(query) == query


@pytest.mark.parametrize(
    "query",
    [
        "купить техподдержку для Nova Optimum",
        "договор на техническую поддержку Nova Optimum",
        "buy a support contract for Nova Optimum",
    ],
)
def test_support_purchase_requests_a_support_offer(query: str) -> None:
    assert [item.mode for item in parse_constraints(query).purchase] == ["support"]


def test_windows_desktop_digital_key_is_evidence_of_a_new_license() -> None:
    name = "Microsoft Windows 11 Pro FQC-10572, электронный ключ"
    facts = {
        "Тип лицензии": ["ESD"],
        "Тип поставки": ["электронная"],
        "Срок действия": ["бессрочная"],
    }
    constraints = parse_constraints("новая лицензия")
    assert check_license(constraints, name, facts)[0].state == "verified"
    assert (
        check_license(constraints, "Microsoft Office, электронный ключ", facts)[0].state
        == "unknown"
    )
    assert check_license(constraints, name + " для обновления", facts)[0].state == "mismatch"
    assert check_license(constraints, name, {"Тип лицензии": ["ESD"]})[0].state == "unknown"


def test_full_license_with_bundled_updates_is_not_an_upgrade() -> None:
    title = "MDaemon Messaging Server (лицензия с подпиской на обновления на 1 год)"
    attrs = {"Тип лицензии": ["Полная версия"]}
    assert check_license(parse_constraints("новая лицензия"), title, attrs)[0].state == "verified"
    renewal = "MDaemon Messaging Server (продление подписки на обновления на 1 год)"
    assert check_license(parse_constraints("новая лицензия"), renewal, {})[0].state == "mismatch"
