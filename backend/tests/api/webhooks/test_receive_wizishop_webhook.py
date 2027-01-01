from fastapi import status
from fastapi.testclient import TestClient

from app.domain.stores.entities import OnlineShopSettings
from tests.factories.factory import Factory


def test_receive_wizishop_webhook(factory: Factory, client: TestClient) -> None:
    factory.stores.create_one(
        online_shop=OnlineShopSettings(
            username="shop",
            password="secret",
            webhook_secret="webhook-secret",
        )
    )

    # Same structure as a real event, reduced to the main fields
    response = client.post(
        "/api/webhooks/wizishop",
        headers={"Wizishop-Webhook-Secret": "webhook-secret"},
        json={
            "event": {
                "op": "INSERT",
                "data": {
                    "old": None,
                    "new": {
                        "id": 1,
                        "status_code": 0,
                        "content": {
                            "id": 1,
                            "public_id": "000001",
                            "status_code": 0,
                            "number_of_products": 6,
                            "total_amount": 151.2,
                            "shippings": [],
                        },
                        "created_at": "2026-12-31T09:51:00+00:00",
                        "updated_at": "2026-12-31T09:51:00+00:00",
                    },
                },
                "created_at": "2026-12-31T09:51:00.545382Z",
                "delivery_info": {"max_retries": 3, "current_retry": 0},
                "type": "order",
            }
        },
    )

    assert response.status_code == status.HTTP_204_NO_CONTENT
