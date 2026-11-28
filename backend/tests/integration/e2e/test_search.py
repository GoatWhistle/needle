import json
from typing import ClassVar

import pytest
from fastapi.testclient import TestClient
from psycopg import connect

from app.domain.inference import Completion, StructuredRequest, Tier, Usage
from app.main import create_app
from app.settings import Settings


def test_catalog_search_click_and_metrics(search_database_url: str) -> None:
    with TestClient(create_app(Settings(database_url=search_database_url))) as client:
        response = client.post("/api/v1/search", json={"query": "астра линукс воронеж"})
        assert response.status_code == 200
        result = response.json()
        assert result["available_count"] >= 4
        first = result["groups"][0]["products"][0]
        assert first["family_id"] == 121231
        labels = [
            first["position_name"],
            *(v for values in first["attributes"].values() for v in values),
        ]
        assert any("воронеж" in label.casefold() for label in labels)
        assert len({p["family_id"] for p in result["groups"][0]["products"] if p["available"]}) >= 4
        assert any(b["kind"] == "complements" and b["products"] for b in result["blocks"])
        endpoint = f"/api/v1/search/{result['search_id']}"
        assert client.get(f"{endpoint}/trace").json()["model_calls"] == 0
        clicked = client.post(
            f"{endpoint}/interaction", json={"family_id": first["family_id"], "action": "click"}
        )
        assert clicked.status_code == 204
        recommendation = next(
            b["products"][0] for b in result["blocks"] if b["kind"] == "complements"
        )
        assert (
            client.post(
                f"{endpoint}/interaction",
                json={"family_id": recommendation["family_id"], "action": "click"},
            ).status_code
            == 204
        )
        assert client.get("/api/v1/metrics").json()["failed"] == 0
        server = client.post("/api/v1/evaluation/search", json={"query": "сервер"}).json()
        assert server["ambiguous"]
        assert {g["label"] for g in server["groups"]} >= {"hardware", "software"}
        assert all(g["shortfall"] == 0 for g in server["groups"])
        assert client.get("/api/v1/metrics").json()["searches"] == 1
        absent = client.post(
            "/api/v1/evaluation/search", json={"query": "Astra Linux Special Edition 99.99"}
        ).json()
        assert len(absent["groups"][0]["products"]) == 4
        assert all(p["role"] == "replacement" for p in absent["groups"][0]["products"])
        scarce = client.post("/api/v1/search", json={"query": "МТС Линк Платиновый Квантовый 741"})
        assert scarce.status_code == 200
        result = scarce.json()
        products = result["groups"][0]["products"]
        priced_matches = [p for p in products if p["role"] in {"exact", "replacement"}]
        assert 0 < len(priced_matches) < 4
        assert result["groups"][0]["shortfall"] == 4 - len(priced_matches)
        endpoint = f"/api/v1/search/{result['search_id']}"
        trace = client.get(f"{endpoint}/trace").json()
        assert trace["priced_matches"] == len(priced_matches)
        assert trace["top_four"][0]["products"] == [
            {key: p[key] for key in ("family_id", "position_id", "role", "compatibility")}
            for p in products
        ]
        clicked = client.post(
            f"{endpoint}/interaction",
            json={"family_id": priced_matches[0]["family_id"], "action": "click"},
        )
        assert clicked.status_code == 204
        metrics = client.get("/api/v1/metrics").json()
        assert metrics["failed"] == 0
        assert metrics["shortfalls"] == 1
        suggested = client.get("/api/v1/suggest", params={"q": "кас"})
        assert suggested.status_code == 200
        assert any(p["available"] and p["price_kopecks"] > 0 for p in suggested.json())


def test_model_rule_appears_in_supplements(search_database_url: str) -> None:
    with connect(search_database_url) as conn:
        rule = conn.execute(
            """
            SELECT reason, origin FROM upsell_rule
            WHERE category_id = 222320 AND needed_category_id = 222323
            """
        ).fetchone()
    assert rule is not None and rule[1] == "model"

    with TestClient(create_app(Settings(database_url=search_database_url))) as client:
        response = client.post(
            "/api/v1/search", json={"query": "астра линукс воронеж", "use_model": False}
        )
        response.raise_for_status()
        result = response.json()

    (block,) = [b for b in result["blocks"] if b["reason_code"] == "222320_222323"]
    assert block["kind"] == "complements" and block["reason"] == rule[0]
    assert block["products"]
    assert all(p["available"] and p["category_id"] == 222323 for p in block["products"])
    top_four = [p for g in result["groups"] for p in g["products"][:4]]
    assert {p["family_id"] for p in block["products"]}.isdisjoint(p["family_id"] for p in top_four)
    assert all(p["compatibility"] for p in top_four if p["role"] == "complement")


class CatalogOnlyModel:
    models: ClassVar[dict[Tier, str]] = {tier: "fixture" for tier in Tier}

    async def complete(self, request: StructuredRequest) -> Completion:
        if "verdicts" in request.schema["properties"]:
            candidates = json.loads(request.prompt)["candidates"]
            return Completion(
                {"verdicts": [{"family_id": f["id"], "verdict": "irrelevant"} for f in candidates]},
                Usage("fixture", input_tokens=10, output_tokens=8),
            )
        return Completion(
            {
                "family_id": None,
                "vendor": None,
                "category_id": None,
                "attributes": [],
                "confidence": 0,
            },
            Usage("fixture", input_tokens=7, output_tokens=5),
        )


def test_configured_search_reuses_postgres_task_cache(
    search_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.main.build_language_model", lambda _: CatalogOnlyModel())
    settings = Settings(database_url=search_database_url)
    with TestClient(create_app(settings)) as client:
        query = {"query": "незнакомый прибор для кабинета", "delivery": "initial"}
        first = client.post("/api/v1/evaluation/search", json=query)
        assert first.status_code == 200
        first_trace = first.json()["trace"]
        assert first_trace["model_calls"] > 0
        repeated = client.post("/api/v1/evaluation/search", json=query)
        assert repeated.status_code == 200
        trace = repeated.json()["trace"]
        assert trace["model_calls"] == 0
        cached = [step for step in trace["steps"] if step.get("cached")]
        assert len(cached) == first_trace["model_calls"]
        assert all(step["input_tokens"] == step["output_tokens"] == 0 for step in cached)
        assert repeated.json()["groups"] == first.json()["groups"]


def test_buyer_profiles_and_search_context(search_database_url: str) -> None:
    with connect(search_database_url) as conn:
        conn.execute("""
            INSERT INTO customer (id, name, segment, purchased_family_ids, synthetic)
            VALUES (999999, 'Private', 'government', '{}', false)
        """)
    with TestClient(create_app(Settings(database_url=search_database_url))) as client:
        profiles = client.get("/api/v1/profiles")
        assert profiles.status_code == 200
        rows = profiles.json()
        assert len(rows) == 16 and [p["id"] for p in rows] == sorted(p["id"] for p in rows)
        assert all(
            p["synthetic"] and set(p) == {"id", "name", "segment", "synthetic"} for p in rows
        )
        by_segment = {p["segment"]: p["id"] for p in rows}
        assert set(by_segment) == {"smb", "government", "corporate", "individual"}
        for route in ("search", "evaluation/search"):
            path = f"/api/v1/{route}"
            assert client.post(path, json={"query": "Office", "customer_id": 0}).status_code == 422
            missing = client.post(path, json={"query": "Office", "customer_id": 999999})
            assert missing.status_code == 404 and missing.json()["code"] == "profile_not_found"
            response = client.post(
                path, json={"query": "Office", "customer_id": by_segment["individual"]}
            )
            assert response.status_code == 200
            result = response.json()
            assert result["trace"]["customer_id"] == by_segment["individual"]
            assert result["trace"]["segment"] == "individual"
            with connect(search_database_url) as conn:
                journal = conn.execute(
                    "SELECT customer_id FROM search_log WHERE id = %s", (result["search_id"],)
                ).fetchone()
            assert journal == ((by_segment["individual"],) if route == "search" else None)
            if route == "search":
                assert (
                    client.get(f"/api/v1/search/{result['search_id']}/trace").json()
                    == result["trace"]
                )
        anon = client.post(
            "/api/v1/evaluation/search", json={"query": "Office", "customer_id": None}
        )
        assert anon.json()["trace"]["segment"] == "smb"
        assert anon.json()["trace"]["customer_id"] is None


def test_buyer_and_evaluation_routes_can_repeat_literal_query(search_database_url: str) -> None:
    with TestClient(create_app(Settings(database_url=search_database_url))) as client:
        for route in ("/api/v1/search", "/api/v1/evaluation/search"):
            corrected = client.post(route, json={"query": "rfcgthcrbq"}).json()
            assert corrected["corrected_query"] == {"text": "касперский", "kind": "layout"}
            literal = client.post(route, json={"query": "rfcgthcrbq", "literal": True}).json()
            assert literal["corrected_query"] is None and literal["trace"]["literal"]
            assert literal["intent"]["normalized"] == "rfcgthcrbq"
            assert literal["available_count"] == literal["trace"]["model_calls"] == 0
            if route == "/api/v1/search":
                trace = client.get(f"/api/v1/search/{literal['search_id']}/trace").json()
                assert trace["literal"]


def test_buyer_and_evaluation_use_the_same_reviewed_scope(search_database_url: str) -> None:
    with TestClient(create_app(Settings(database_url=search_database_url))) as client:
        query = {"query": "корпоративные почтовые ящики", "use_model": False}
        responses = [
            client.post(path, json=query)
            for path in ("/api/v1/search", "/api/v1/evaluation/search")
        ]
        for response in responses:
            response.raise_for_status()
        buyer, evaluation = [r.json() for r in responses]
        assert buyer["groups"] == evaluation["groups"]
        for row in (buyer, evaluation):
            scope = next(s for s in row["trace"]["steps"] if s["name"] == "category_scope")
            assert [m["id"] for m in scope["matches"]] == ["mail"]
            assert row["groups"][0]["products"]
