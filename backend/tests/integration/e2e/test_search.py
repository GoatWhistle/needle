from fastapi.testclient import TestClient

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
        scarce = client.post("/api/v1/search", json={"query": "Astra Linux Special Edition 99.99"})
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
