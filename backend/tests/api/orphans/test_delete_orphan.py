import uuid

from cleanstack.mongo import MongoDocument
from fastapi import status
from fastapi.testclient import TestClient
from pymongo.synchronous.database import Database

from tests.factories.articles import generate_raw_article
from tests.factories.factory import Factory
from tests.mocks.pos_manager import FakePOSManager


def test_delete_orphan(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
    database: Database[MongoDocument],
) -> None:
    store = factory.stores.create_one()
    raw = generate_raw_article()
    fake_pos_manager.add_articles([raw])
    orphan = factory.orphans.create_one(store_id=store.id, pos_id=raw.id)

    response = client.delete(f"/api/orphans/{orphan.id}")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert fake_pos_manager.articles == []
    assert database["orphans"].find_one({"_id": orphan.id}) is None


def test_delete_orphan_not_found(tokens: None, client: TestClient) -> None:
    response = client.delete(f"/api/orphans/{uuid.uuid7()}")

    assert response.status_code == status.HTTP_404_NOT_FOUND


def test_delete_orphan_pos_failure(
    factory: Factory,
    tokens: None,
    client: TestClient,
    database: Database[MongoDocument],
) -> None:
    store = factory.stores.create_one()
    # Not in the POS: the deletion fails there
    orphan = factory.orphans.create_one(store_id=store.id)

    response = client.delete(f"/api/orphans/{orphan.id}")

    assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    # Still listed: nothing was deleted
    assert database["orphans"].find_one({"_id": orphan.id}) is not None
