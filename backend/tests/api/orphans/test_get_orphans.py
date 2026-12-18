from decimal import Decimal

from fastapi import status
from fastapi.testclient import TestClient

from tests.factories.factory import Factory

PRICE = Decimal("12.50")


def test_get_orphans(factory: Factory, tokens: None, client: TestClient) -> None:
    factory.orphans.create_one(store_name="Pessac", name="Whisky B", price=PRICE)
    factory.orphans.create_one(store_name="Angoulême", name="Rhum", price=PRICE)
    factory.orphans.create_one(store_name="Pessac", name="Whisky A", price=PRICE)

    response = client.get("/api/orphans")

    assert response.status_code == status.HTTP_200_OK
    # By store, then by name
    assert [(o["store_name"], o["name"]) for o in response.json()] == [
        ("Angoulême", "Rhum"),
        ("Pessac", "Whisky A"),
        ("Pessac", "Whisky B"),
    ]
    assert response.json()[0]["price"] == float(PRICE)


def test_get_orphans_without_any(tokens: None, client: TestClient) -> None:
    response = client.get("/api/orphans")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []
