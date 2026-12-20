import uuid
from decimal import Decimal

from cleanstack.mongo import MongoDocument
from fastapi import status
from fastapi.testclient import TestClient
from pymongo.synchronous.database import Database

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.pos import PosField
from app.domain.articles.entities.sync import SyncStatus
from tests.factories.factory import Factory

PRICE = Decimal("9.90")
POS_PRICE = 12.5


def drift(
    database: Database[MongoDocument],
    article: Article,
    store_id: str,
    changes: dict[str, object],
    pos_status: SyncStatus = SyncStatus.DRIFTED,
) -> None:
    # As the synchronization leaves it: the POS has other values than the app
    raw_changes = {
        f"store_mapping.{store_id}.pos.raw.{k}": v for k, v in changes.items()
    }
    database["articles"].update_one(
        {"_id": article.id},
        {
            "$set": {
                f"store_mapping.{store_id}.pos.status": pos_status,
                **raw_changes,
            }
        },
    )


def test_price_and_name_changed_in_one_store(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    stores = factory.stores.create_many(3)
    article = factory.articles.create_one(stores=stores, price=PRICE)
    store_id = str(stores[0].id)
    drift(
        database,
        article=article,
        store_id=store_id,
        changes={"name": "Changed in the POS", "full_price": POS_PRICE},
    )

    response = client.get(f"/api/articles/{article.id}/pos-differences")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == [
        {
            "store_id": store_id,
            "store_name": stores[0].name,
            "differences": [
                {
                    "field": PosField.NAME,
                    "app": article.name,
                    "pos": "Changed in the POS",
                },
                {"field": PosField.PRICE, "app": "9.9", "pos": "12.5"},
            ],
        }
    ]


def test_category_changed_shows_its_name(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    stores = factory.stores.create_many(3)
    article = factory.articles.create_one(stores=stores)
    other_category = factory.categories.create_one(stores=stores, name="Rhum")
    store_id = str(stores[0].id)
    drift(
        database,
        article=article,
        store_id=store_id,
        changes={"category_id": other_category.store_mapping[store_id].id},
    )

    response = client.get(f"/api/articles/{article.id}/pos-differences")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()[0]["differences"] == [
        {"field": PosField.CATEGORY, "app": article.category, "pos": "Rhum"}
    ]


def test_category_unknown_to_the_app(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    article = factory.articles.create_one()
    store_id = next(iter(article.store_mapping))
    drift(
        database,
        article=article,
        store_id=store_id,
        changes={"category_id": "unknown"},
    )

    response = client.get(f"/api/articles/{article.id}/pos-differences")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()[0]["differences"] == [
        {"field": PosField.CATEGORY, "app": article.category, "pos": None}
    ]


def test_no_tax_in_the_pos(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    article = factory.articles.create_one()
    store_id = next(iter(article.store_mapping))
    drift(database, article=article, store_id=store_id, changes={"taxes": []})

    response = client.get(f"/api/articles/{article.id}/pos-differences")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()[0]["differences"] == [
        {"field": PosField.TAX, "app": str(article.tax_rate), "pos": None}
    ]


def test_update_failed_shows_the_values_not_sent(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    article = factory.articles.create_one(price=PRICE)
    store_id = next(iter(article.store_mapping))
    # The POS still has its old price: the update to the price of the app failed
    drift(
        database,
        article=article,
        store_id=store_id,
        changes={"full_price": POS_PRICE},
        pos_status=SyncStatus.OUT_OF_SYNC,
    )

    response = client.get(f"/api/articles/{article.id}/pos-differences")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()[0]["differences"] == [
        {"field": PosField.PRICE, "app": "9.9", "pos": "12.5"}
    ]


def test_no_differences_when_the_category_is_unknown_in_the_pos(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    article = factory.articles.create_one()
    store_id = next(iter(article.store_mapping))
    drift(
        database,
        article=article,
        store_id=store_id,
        changes={"name": "Changed in the POS"},
    )
    # The category of the article has no Tactill id in this store
    database["categories"].update_one(
        {"name": article.category},
        {"$unset": {f"store_mapping.{store_id}": ""}},
    )

    response = client.get(f"/api/articles/{article.id}/pos-differences")

    assert response.status_code == status.HTTP_200_OK
    assert response.json()[0]["differences"] == []


def test_no_differences_when_not_drifted(
    factory: Factory,
    tokens: None,
    client: TestClient,
) -> None:
    article = factory.articles.create_one()

    response = client.get(f"/api/articles/{article.id}/pos-differences")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == []


def test_unknown_article(tokens: None, client: TestClient) -> None:
    response = client.get(f"/api/articles/{uuid.uuid7()}/pos-differences")

    assert response.status_code == status.HTTP_404_NOT_FOUND
