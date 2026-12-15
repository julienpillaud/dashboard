from cleanstack.mongo import MongoDocument
from fastapi import status
from fastapi.testclient import TestClient
from pymongo.synchronous.database import Database

from app.domain.articles.entities.pos import POSStatus
from tests.factories.factory import Factory
from tests.mocks.pos_manager import FakePOSManager

NEW_STOCK = 42


def test_synchronize_updates_the_changed_copies(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    raws = [p.raw for p in article.store_mapping.values() if p.raw]
    # The stock changed in the POS of every store
    changed_raws = [
        raw.model_copy(update={"stock_quantity": NEW_STOCK}) for raw in raws
    ]
    fake_pos_manager.add_articles(changed_raws)

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"updated": 1, "failed_stores": []}
    saved = client.get("/api/articles").json()["items"][0]
    for mapping in saved["store_mapping"].values():
        assert mapping["raw"]["stock_quantity"] == NEW_STOCK
        assert mapping["status"] == POSStatus.SYNCED


def test_synchronize_without_changes(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    fake_pos_manager.add_articles(
        [p.raw for p in article.store_mapping.values() if p.raw]
    )

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"updated": 0, "failed_stores": []}


def test_synchronize_keeps_the_copies_missing_from_the_pos(
    factory: Factory,
    tokens: None,
    client: TestClient,
) -> None:
    # The fake POS is empty: nothing to compare, the article is left as it is
    article = factory.articles.create_one()

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"updated": 0, "failed_stores": []}
    saved = client.get("/api/articles").json()["items"][0]
    for store_id, pos_article in article.store_mapping.items():
        assert pos_article.raw is not None
        assert saved["store_mapping"][store_id]["raw"]["id"] == pos_article.raw.id


def test_synchronize_skips_the_stores_not_created(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    factory.articles.create_one(status=POSStatus.NOT_CREATED)
    # An unrelated article in the POS: nothing to link it to
    unrelated = factory.articles.build()
    fake_pos_manager.add_articles(
        [p.raw for p in unrelated.store_mapping.values() if p.raw]
    )

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"updated": 0, "failed_stores": []}


def test_synchronize_detects_a_drift(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    store_ids = list(article.store_mapping)
    raws = [p.raw for p in article.store_mapping.values() if p.raw]
    # The price was changed by hand in the POS of the first store
    raws[0] = raws[0].model_copy(update={"full_price": 999.0})
    fake_pos_manager.add_articles(raws)

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"updated": 1, "failed_stores": []}
    saved = client.get("/api/articles").json()["items"][0]["store_mapping"]
    assert saved[store_ids[0]]["status"] == POSStatus.DRIFTED
    for store_id in store_ids[1:]:
        assert saved[store_id]["status"] == POSStatus.SYNCED


def test_synchronize_detects_a_drift_already_in_the_copy(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
    database: Database[MongoDocument],
) -> None:
    # Changed in the POS before drifts were detected: the copy already has it
    article = factory.articles.create_one()
    store_id = next(iter(article.store_mapping))
    raw = article.store_mapping[store_id].raw
    assert raw is not None
    drifted_raw = raw.model_copy(update={"name": "Changed in the POS"})
    database["articles"].update_one(
        {"_id": article.id},
        {"$set": {f"store_mapping.{store_id}.raw.name": drifted_raw.name}},
    )
    # The POS returns the same copy: nothing new, but it differs from the app
    fake_pos_manager.add_articles([drifted_raw])

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_200_OK
    saved = client.get("/api/articles").json()["items"][0]["store_mapping"]
    assert saved[store_id]["status"] == POSStatus.DRIFTED


def test_synchronize_drift_undone_in_the_pos(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    # Drifted, then put back by hand in the POS: synced again
    article = factory.articles.create_one(status=POSStatus.DRIFTED)
    fake_pos_manager.add_articles(
        [p.raw for p in article.store_mapping.values() if p.raw]
    )

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_200_OK
    saved = client.get("/api/articles").json()["items"][0]["store_mapping"]
    for mapping in saved.values():
        assert mapping["status"] == POSStatus.SYNCED
