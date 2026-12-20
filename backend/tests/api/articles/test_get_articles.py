from cleanstack.mongo import MongoDocument
from fastapi import status
from fastapi.testclient import TestClient
from pymongo.synchronous.database import Database

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.sync import SyncStatus
from tests.factories.factory import Factory


def create_articles(
    factory: Factory,
    database: Database[MongoDocument],
) -> dict[str, Article]:
    # Same stores, tax and category for every article
    stores = factory.stores.create_many(3)
    tax = factory.taxes.create_one(stores=stores)
    category = factory.categories.create_one(stores=stores)

    def create(pos_status: SyncStatus = SyncStatus.SYNCED) -> Article:
        return factory.articles.create_one(
            stores=stores, tax=tax, category=category, status=pos_status
        )

    # Only one store has an issue
    partly_out_of_sync = create()
    database["articles"].update_one(
        {"_id": partly_out_of_sync.id},
        {"$set": {f"store_mapping.{stores[0].id}.pos.status": SyncStatus.OUT_OF_SYNC}},
    )

    return {
        "synced": create(),
        "not_created": create(SyncStatus.NOT_CREATED),
        "out_of_sync": create(SyncStatus.OUT_OF_SYNC),
        "partly_out_of_sync": partly_out_of_sync,
    }


def test_get_articles(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    articles = create_articles(factory, database)

    response = client.get("/api/articles")

    assert response.status_code == status.HTTP_200_OK
    result = response.json()
    assert result["total"] == len(articles)


def test_get_articles_with_anomaly(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    articles = create_articles(factory, database)

    response = client.get("/api/articles", params={"filter": "pos_status=anomaly"})

    assert response.status_code == status.HTTP_200_OK
    result = response.json()
    expected_ids = {
        str(articles[key].id)
        for key in ("not_created", "out_of_sync", "partly_out_of_sync")
    }
    assert {item["id"] for item in result["items"]} == expected_ids
    assert result["total"] == len(expected_ids)
