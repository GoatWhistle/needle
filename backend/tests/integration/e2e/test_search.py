import json
from typing import ClassVar

import pytest
from fastapi.testclient import TestClient
from psycopg import connect

from app.domain.inference import Completion, StructuredRequest, Tier, Usage
from app.main import create_app
from app.settings import LanguageProvider, Settings


def test_catalog_search_click_and_metrics(search_database_url: str) -> None:
    with TestClient(
        create_app(
            Settings(database_url=search_database_url, language_provider=LanguageProvider.NONE)
        )
    ) as client:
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
        preview = client.get("/api/v1/store/preview", params={"q": "астра линукс воронеж"})
        assert preview.status_code == 200
        assert preview.json()["groups"][0]["products"][0]["family_id"] == 121231
        assert "trace" not in preview.json()
        choices = client.get("/api/v1/search/alternatives", params={"q": "касперский"})
        assert choices.status_code == 200
        assert any(choice["kind"] == "example" for choice in choices.json())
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


class CatalogOnlyModel:
    models: ClassVar[dict[Tier, str]] = {tier: "fixture" for tier in Tier}

    async def complete(self, request: StructuredRequest) -> Completion:
        if "picks" in request.schema["properties"]:
            candidates = json.loads(request.prompt)["candidates"]
            return Completion(
                {"picks": [{"id": candidates[0]["id"], "reason": "Fixture"}], "abstain": False},
                Usage("fixture", input_tokens=10, output_tokens=8),
            )
        return Completion(
            {
                "vendor": None,
                "task": "office",
                "product": "Office",
                "rewrite": "офисный пакет",
                "constraints": [],
                "abstain": False,
            },
            Usage("fixture", input_tokens=7, output_tokens=5),
        )


def test_configured_search_reuses_postgres_task_cache(
    search_database_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.main.build_language_model", lambda _: CatalogOnlyModel())
    settings = Settings(database_url=search_database_url)
    with TestClient(create_app(settings)) as client:
        query = {"query": "офис"}
        first = client.post("/api/v1/evaluation/search", json=query)
        assert first.status_code == 200
        first_trace = first.json()["trace"]
        assert first_trace["model_calls"] == 2
        result = first.json()
        assert first_trace["model_selected_ids"]
        assert not result["ambiguous"]
        scopes = [step for step in first_trace["steps"] if step["name"] == "category_scope"]
        assert scopes[-1]["matches"][0]["id"] == "office"
        assert result["groups"][0]["products"][0]["product_type"] == "software"
        assert client.get(f"/api/v1/search/{first.json()['search_id']}/trace").status_code == 404
        buyer = client.post("/api/v1/search", json=query)
        assert buyer.json()["groups"] == first.json()["groups"]
        assert "trace" not in buyer.json()
        assert (
            client.get(f"/api/v1/search/{buyer.json()['search_id']}/trace").json()["model_calls"]
            == 0
        )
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
    with TestClient(
        create_app(
            Settings(database_url=search_database_url, language_provider=LanguageProvider.NONE)
        )
    ) as client:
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
            trace = (
                result.get("trace")
                or client.get(f"/api/v1/search/{result['search_id']}/trace").json()
            )
            assert trace["customer_id"] == by_segment["individual"]
            assert trace["segment"] == "individual"
            with connect(search_database_url) as conn:
                journal = conn.execute(
                    "SELECT customer_id FROM search_log WHERE id = %s", (result["search_id"],)
                ).fetchone()
            assert journal == ((by_segment["individual"],) if route == "search" else None)
            if route == "search":
                assert "trace" not in result
        anon = client.post(
            "/api/v1/evaluation/search", json={"query": "Office", "customer_id": None}
        )
        assert anon.json()["trace"]["segment"] == "smb"
        assert anon.json()["trace"]["customer_id"] is None


def test_buyer_and_evaluation_routes_can_repeat_literal_query(search_database_url: str) -> None:
    with TestClient(
        create_app(
            Settings(database_url=search_database_url, language_provider=LanguageProvider.NONE)
        )
    ) as client:
        for route in ("/api/v1/search", "/api/v1/evaluation/search"):
            corrected = client.post(route, json={"query": "rfcgthcrbq"}).json()
            assert corrected["corrected_query"] == {"text": "касперский", "kind": "layout"}
            literal = client.post(route, json={"query": "rfcgthcrbq", "literal": True}).json()
            trace = (
                literal.get("trace")
                or client.get(f"/api/v1/search/{literal['search_id']}/trace").json()
            )
            assert literal["corrected_query"] is None and trace["literal"]
            assert literal["intent"]["normalized"] == "rfcgthcrbq"
            assert literal["available_count"] == trace["model_calls"] == 0
            if route == "/api/v1/search":
                trace = client.get(f"/api/v1/search/{literal['search_id']}/trace").json()
                assert trace["literal"]


def test_buyer_and_evaluation_use_the_same_reviewed_scope(search_database_url: str) -> None:
    with TestClient(
        create_app(
            Settings(database_url=search_database_url, language_provider=LanguageProvider.NONE)
        )
    ) as client:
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
            trace = (
                row.get("trace") or client.get(f"/api/v1/search/{row['search_id']}/trace").json()
            )
            scope = next(s for s in trace["steps"] if s["name"] == "category_scope")
            assert [m["id"] for m in scope["matches"]] == ["mail"]
            assert row["groups"][0]["products"]
