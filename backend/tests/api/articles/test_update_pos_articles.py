import uuid
from decimal import Decimal

from cleanstack.mongo import MongoDocument
from fastapi import status
from fastapi.testclient import TestClient
from pymongo.synchronous.database import Database

from app.domain.articles.entities.sync import SyncStatus
from tests.factories.factory import Factory
from tests.mocks.pos_manager import FakePOSManager

PRICE = Decimal("9.90")


def test_update_pos_articles_not_created(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
    database: Database[MongoDocument],
) -> None:
    article = factory.articles.create_one(price=PRICE, status=SyncStatus.NOT_CREATED)
    before = database["articles"].find_one({"_id": article.id})
    assert before is not None

    response = client.put(f"/api/articles/{article.id}/pos-articles")

    assert response.status_code == status.HTTP_200_OK
    # Created in every store, with the values of the article
    assert len(fake_pos_manager.articles) == len(article.store_mapping)
    for store_article in response.json()["store_mapping"].values():
        mapping = store_article["pos"]
        assert mapping["status"] == SyncStatus.SYNCED
        assert mapping["price"] == float(PRICE)
        assert mapping["raw"]["name"] == article.name

    # The article itself is not changed
    after = database["articles"].find_one({"_id": article.id})
    assert after is not None
    assert after["updated_at"] == before["updated_at"]


def test_update_pos_articles_deleted(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one(price=PRICE, status=SyncStatus.DELETED)

    response = client.put(f"/api/articles/{article.id}/pos-articles")

    assert response.status_code == status.HTTP_200_OK
    # Created again in every store, with the values of the article
    assert len(fake_pos_manager.articles) == len(article.store_mapping)
    for store_article in response.json()["store_mapping"].values():
        mapping = store_article["pos"]
        assert mapping["status"] == SyncStatus.SYNCED
        assert mapping["price"] == float(PRICE)
        assert mapping["raw"]["name"] == article.name


def test_update_pos_articles_out_of_sync(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one(price=PRICE, status=SyncStatus.OUT_OF_SYNC)
    pos_articles = [p.pos.raw for p in article.store_mapping.values() if p.pos.raw]
    fake_pos_manager.add_articles(pos_articles)

    response = client.put(f"/api/articles/{article.id}/pos-articles")

    assert response.status_code == status.HTTP_200_OK
    # Sent again to every store, with the price stored in the app
    assert sorted(fake_pos_manager.update_calls) == sorted(p.id for p in pos_articles)
    for store_article in response.json()["store_mapping"].values():
        mapping = store_article["pos"]
        assert mapping["status"] == SyncStatus.SYNCED
        assert mapping["price"] == float(PRICE)


def test_update_pos_articles_synced_calls_nothing(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()

    response = client.put(f"/api/articles/{article.id}/pos-articles")

    assert response.status_code == status.HTTP_200_OK
    assert fake_pos_manager.update_calls == []
    assert fake_pos_manager.articles == []
    for store_article in response.json()["store_mapping"].values():
        mapping = store_article["pos"]
        assert mapping["status"] == SyncStatus.SYNCED


def test_update_pos_articles_pos_failure(
    factory: Factory,
    tokens: None,
    client: TestClient,
) -> None:
    # The fake POS is empty: every update fails with an unknown article
    article = factory.articles.create_one(price=PRICE, status=SyncStatus.OUT_OF_SYNC)

    response = client.put(f"/api/articles/{article.id}/pos-articles")

    assert response.status_code == status.HTTP_200_OK
    for store_article in response.json()["store_mapping"].values():
        mapping = store_article["pos"]
        assert mapping["status"] == SyncStatus.OUT_OF_SYNC
        assert mapping["price"] == float(PRICE)


def test_update_pos_articles_category_missing_in_the_pos(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    # The category has no POS id in the last store
    stores = factory.stores.create_many(3)
    article = factory.articles.create_one(
        stores=stores,
        tax=factory.taxes.create_one(stores=stores),
        category=factory.categories.create_one(stores=stores[:2]),
        status=SyncStatus.NOT_CREATED,
    )

    response = client.put(f"/api/articles/{article.id}/pos-articles")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert fake_pos_manager.articles == []


def test_update_pos_articles_not_found(
    tokens: None,
    client: TestClient,
) -> None:
    response = client.put(f"/api/articles/{uuid.uuid7()}/pos-articles")

    assert response.status_code == status.HTTP_404_NOT_FOUND
