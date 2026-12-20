from datetime import datetime

from cleanstack.mongo import MongoDocument
from fastapi import status
from fastapi.testclient import TestClient
from pymongo.synchronous.database import Database

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.online import OnlineArticle, RawOnlineArticle
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.online import get_online_sku
from app.domain.stores.entities import OnlineShopSettings
from tests.factories.articles import generate_raw_article
from tests.factories.factory import Factory
from tests.mocks.online_shop_manager import FakeOnlineShopManager
from tests.mocks.pos_manager import FakePOSManager

NEW_STOCK = 42
ORPHAN_PRICE = 12.5
ORPHAN_STOCK = 6
ONLINE_STOCK = 2


def test_synchronize_updates_the_changed_copies(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    raws = [p.pos.raw for p in article.store_mapping.values() if p.pos.raw]
    # The stock changed in the POS of every store
    changed_raws = [
        raw.model_copy(update={"stock_quantity": NEW_STOCK}) for raw in raws
    ]
    fake_pos_manager.add_articles(changed_raws)

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    saved = client.get("/api/articles").json()["items"][0]
    for store_article in saved["store_mapping"].values():
        mapping = store_article["pos"]
        assert mapping["raw"]["stock_quantity"] == NEW_STOCK
        assert mapping["status"] == SyncStatus.SYNCED


def test_synchronize_without_changes(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    fake_pos_manager.add_articles(
        [p.pos.raw for p in article.store_mapping.values() if p.pos.raw]
    )

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT


def test_synchronize_detects_a_deletion(
    factory: Factory,
    tokens: None,
    client: TestClient,
) -> None:
    # The fake POS is empty: the article was deleted by hand in every POS
    factory.articles.create_one()

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    saved = client.get("/api/articles").json()["items"][0]
    for store_article in saved["store_mapping"].values():
        mapping = store_article["pos"]
        assert mapping["status"] == SyncStatus.DELETED
        assert mapping["raw"] is None


def test_synchronize_keeps_the_copies_when_the_pos_does_not_answer(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    fake_pos_manager.unavailable = True

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    saved = client.get("/api/articles").json()["items"][0]
    for store_id, store_article in article.store_mapping.items():
        pos_article = store_article.pos
        assert pos_article.raw is not None
        assert saved["store_mapping"][store_id]["pos"]["status"] == SyncStatus.SYNCED
        assert (
            saved["store_mapping"][store_id]["pos"]["raw"]["id"] == pos_article.raw.id
        )


def test_synchronize_skips_the_stores_not_created(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    factory.articles.create_one(status=SyncStatus.NOT_CREATED)
    # An unrelated article in the POS: nothing to link it to
    unrelated = factory.articles.build()
    fake_pos_manager.add_articles(
        [p.pos.raw for p in unrelated.store_mapping.values() if p.pos.raw]
    )

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT


def test_synchronize_detects_a_drift(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    store_ids = list(article.store_mapping)
    raws = [p.pos.raw for p in article.store_mapping.values() if p.pos.raw]
    # The price was changed by hand in the POS of the first store
    raws[0] = raws[0].model_copy(update={"full_price": 999.0})
    fake_pos_manager.add_articles(raws)

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    saved = client.get("/api/articles").json()["items"][0]["store_mapping"]
    assert saved[store_ids[0]]["pos"]["status"] == SyncStatus.DRIFTED
    for store_id in store_ids[1:]:
        assert saved[store_id]["pos"]["status"] == SyncStatus.SYNCED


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
    raw = article.store_mapping[store_id].pos.raw
    assert raw is not None
    drifted_raw = raw.model_copy(update={"name": "Changed in the POS"})
    database["articles"].update_one(
        {"_id": article.id},
        {"$set": {f"store_mapping.{store_id}.pos.raw.name": drifted_raw.name}},
    )
    # The POS returns the same copy: nothing new, but it differs from the app
    fake_pos_manager.add_articles([drifted_raw])

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    saved = client.get("/api/articles").json()["items"][0]["store_mapping"]
    assert saved[store_id]["pos"]["status"] == SyncStatus.DRIFTED


def test_synchronize_drift_undone_in_the_pos(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    # Drifted, then put back by hand in the POS: synced again
    article = factory.articles.create_one(status=SyncStatus.DRIFTED)
    fake_pos_manager.add_articles(
        [p.pos.raw for p in article.store_mapping.values() if p.pos.raw]
    )

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    saved = client.get("/api/articles").json()["items"][0]["store_mapping"]
    for store_article in saved.values():
        assert store_article["pos"]["status"] == SyncStatus.SYNCED


def test_synchronize_lists_the_orphans(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    article = factory.articles.create_one()
    fake_pos_manager.add_articles(
        [p.pos.raw for p in article.store_mapping.values() if p.pos.raw]
    )
    # Created by hand in the POS of one store, in a category of the app
    store_id, store_article = next(iter(article.store_mapping.items()))
    pos_article = store_article.pos
    assert pos_article.raw is not None
    orphan = generate_raw_article(
        name="Created in the POS",
        full_price=ORPHAN_PRICE,
        category_id=pos_article.raw.category_id,
        stock_quantity=ORPHAN_STOCK,
        barcode="5010327000176",
    )
    fake_pos_manager.add_articles([orphan])

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    orphans = client.get("/api/orphans").json()
    # The article of the app is linked: never an orphan
    assert len(orphans) == 1
    assert orphans[0]["store_id"] == store_id
    assert orphans[0]["pos_id"] == orphan.id
    assert orphans[0]["name"] == "Created in the POS"
    assert orphans[0]["category"] == article.category
    assert orphans[0]["price"] == ORPHAN_PRICE
    assert orphans[0]["stock_quantity"] == ORPHAN_STOCK
    assert orphans[0]["barcode"] == "5010327000176"
    assert datetime.fromisoformat(orphans[0]["created_at"]) == orphan.created_at


def test_synchronize_ignores_the_categories_unknown_to_the_app(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    factory.articles.create_one()
    # Bar, deposits...: a category of the POS the app does not manage
    fake_pos_manager.add_articles([generate_raw_article(category_id="bar-category")])

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert client.get("/api/orphans").json() == []


def create_orphan_in_pos(
    factory: Factory,
    fake_pos_manager: FakePOSManager,
    price: float | None = ORPHAN_PRICE,
) -> None:
    # One store, and an article of its POS in a category of the app
    stores = factory.stores.create_many(1)
    category = factory.categories.create_one(stores=stores)
    category_id = category.store_mapping[str(stores[0].id)].id
    fake_pos_manager.add_articles(
        [generate_raw_article(full_price=price, category_id=category_id)]
    )


def test_synchronize_lists_an_orphan_without_price(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    create_orphan_in_pos(factory, fake_pos_manager, price=None)

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    orphans = client.get("/api/orphans").json()
    assert len(orphans) == 1
    assert orphans[0]["price"] is None


def test_synchronize_replaces_the_orphans(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    create_orphan_in_pos(factory, fake_pos_manager)
    client.post("/api/articles/synchronize")
    assert len(client.get("/api/orphans").json()) == 1
    # Deleted from the POS since: no longer an orphan
    fake_pos_manager.articles.clear()

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert client.get("/api/orphans").json() == []


def test_synchronize_keeps_the_orphans_when_the_pos_does_not_answer(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    create_orphan_in_pos(factory, fake_pos_manager)
    client.post("/api/articles/synchronize")
    orphans = client.get("/api/orphans").json()
    assert len(orphans) == 1
    fake_pos_manager.unavailable = True

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert client.get("/api/orphans").json() == orphans


def test_synchronize_keeps_the_id_of_a_known_orphan(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    create_orphan_in_pos(factory, fake_pos_manager)
    client.post("/api/articles/synchronize")
    orphan_id = client.get("/api/orphans").json()[0]["id"]

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    orphans = client.get("/api/orphans").json()
    assert [orphan["id"] for orphan in orphans] == [orphan_id]


def test_synchronize_keeps_the_copies_when_the_pos_cannot_be_reached(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    factory.articles.create_one()
    fake_pos_manager.unreachable = True

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT


def create_online_article(
    factory: Factory,
    fake_pos_manager: FakePOSManager,
    fake_online_shop_manager: FakeOnlineShopManager,
    with_online_shop: bool = True,
) -> Article:
    # In the POS with NEW_STOCK, in the online shop with ONLINE_STOCK
    online_shop = None
    if with_online_shop:
        online_shop = OnlineShopSettings(username="shop", password="secret")
    store = factory.stores.create_one(online_shop=online_shop)
    article = factory.articles.create_one(
        stores=[store],
        stock_quantity=NEW_STOCK,
        online_shop=OnlineArticle(status=SyncStatus.SYNCED),
    )
    pos_raw = article.store_mapping[str(store.id)].pos.raw
    assert pos_raw is not None
    fake_pos_manager.add_articles([pos_raw])
    fake_online_shop_manager.articles.append(
        RawOnlineArticle(
            id="1",
            sku=get_online_sku(article),
            label=article.name,
            stock=ONLINE_STOCK,
            status="visible",
        )
    )
    return article


def test_synchronize_sends_the_stocks_to_the_online_shop(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
    fake_online_shop_manager: FakeOnlineShopManager,
) -> None:
    create_online_article(factory, fake_pos_manager, fake_online_shop_manager)

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert fake_online_shop_manager.articles[0].stock == NEW_STOCK


def test_synchronize_skips_a_store_without_online_shop(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
    fake_online_shop_manager: FakeOnlineShopManager,
) -> None:
    create_online_article(
        factory,
        fake_pos_manager,
        fake_online_shop_manager,
        with_online_shop=False,
    )

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert fake_online_shop_manager.articles[0].stock == ONLINE_STOCK


def test_synchronize_sends_no_stock_when_the_pos_does_not_answer(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
    fake_online_shop_manager: FakeOnlineShopManager,
) -> None:
    create_online_article(factory, fake_pos_manager, fake_online_shop_manager)
    fake_pos_manager.unavailable = True

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert fake_online_shop_manager.articles[0].stock == ONLINE_STOCK


def test_synchronize_goes_on_when_the_online_shop_does_not_answer(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
    fake_online_shop_manager: FakeOnlineShopManager,
) -> None:
    create_online_article(factory, fake_pos_manager, fake_online_shop_manager)
    fake_online_shop_manager.unavailable = True

    response = client.post("/api/articles/synchronize")

    assert response.status_code == status.HTTP_204_NO_CONTENT
    assert fake_online_shop_manager.articles[0].stock == ONLINE_STOCK
