from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import LanguageProvider, Settings


def test_named_product_with_only_renewals_keeps_the_family_visible(
    search_database_url: str,
) -> None:
    with TestClient(
        create_app(
            Settings(database_url=search_database_url, language_provider=LanguageProvider.NONE)
        )
    ) as client:
        for text, role in (("max patrol", "requested"), ("max patrol продление", "exact")):
            result = client.post("/api/v1/search", json={"query": text}).json()
            first = result["groups"][0]["products"][0]
            assert first["family_id"] == 437421
            assert first["role"] == role
            if role == "requested":
                assert first["renewal_only"] and not first["available"]
            else:
                assert first["available"] and first["price_kopecks"] > 0
            assert "trace" not in result


def test_short_ecosystem_name_retains_purchasable_products(search_database_url: str) -> None:
    with TestClient(
        create_app(
            Settings(database_url=search_database_url, language_provider=LanguageProvider.NONE)
        )
    ) as client:
        result = client.post("/api/v1/search", json={"query": "1с"}).json()
        first = result["groups"][0]["products"][0]
        assert first["name"].casefold().startswith(("1с", "1c"))
        assert first["available"] and first["price_kopecks"] > 0
