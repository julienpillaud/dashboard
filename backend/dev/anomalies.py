"""Create one case of each POS anomaly in the local data (used with POS_MODE=fake).

Run after just db-local, once the real anomalies are fixed. Each case is made
on a different article, picked at random among the synced ones, and printed
so it can be found in the anomalies tab. Several anomalies are grouped on one
article when they can be. Then click "Synchroniser": the drifts, the deletion
and the article created in the POS are detected, the other statuses are
already set.

Only the local database and the fake POS of each store are changed: the
settings always point to the local MongoDB here (mongo_local=True).
Usage: just anomalies
"""

import logging
import random
from collections.abc import Callable
from typing import NamedTuple

from bson import ObjectId
from cleanstack.mongo import MongoDocument
from pymongo import MongoClient
from pymongo.database import Database

from app.core.settings import Settings
from app.infrastructure.fake_pos.manager import get_fake_pos_database_name

logger = logging.getLogger("dev.anomalies")


class Store(NamedTuple):
    id: str
    name: str
    pos: Database[MongoDocument]  # its fake POS


class Local(NamedTuple):
    """The local database, and the stores with their fake POS, by slug."""

    database: Database[MongoDocument]
    stores: dict[str, Store]


def change_in_pos(store: Store, article: MongoDocument, changes: MongoDocument) -> None:
    # As if changed by hand in the POS of this store
    pos_id = article["store_mapping"][store.id]["pos"]["raw"]["id"]
    store.pos["articles"].update_one({"id": pos_id}, {"$set": changes})


def change_in_app(
    local: Local,
    store: Store,
    article: MongoDocument,
    changes: MongoDocument,
) -> None:
    # As if left so by a POS call that failed
    store_changes = {f"store_mapping.{store.id}.pos.{k}": v for k, v in changes.items()}
    local.database["articles"].update_one(
        {"_id": article["_id"]}, {"$set": store_changes}
    )


def pos_price(store: Store, article: MongoDocument) -> float:
    return float(article["store_mapping"][store.id]["pos"]["raw"]["full_price"])


def random_other_pos_id(
    local: Local,
    collection: str,
    store: Store,
    current_ids: list[str],
) -> str:
    # A category or a tax of this store, other than the current one(s)
    other_ids = []
    for entity in local.database[collection].find():
        pos_entity = entity["store_mapping"].get(store.id)
        if pos_entity is not None and pos_entity["id"] not in current_ids:
            other_ids.append(pos_entity["id"])
    return random.choice(other_ids)


def drifted(local: Local, article: MongoDocument) -> str:
    # Every field compared, in one store, and a category unknown to the app in another
    store = local.stores["pessac"]
    raw = article["store_mapping"][store.id]["pos"]["raw"]
    changes = {
        "name": f"{article['name']} (caisse)",
        "full_price": pos_price(store, article) + 1,
        "category_id": random_other_pos_id(
            local, "categories", store, current_ids=[raw["category_id"]]
        ),
        "taxes": [random_other_pos_id(local, "taxes", store, current_ids=raw["taxes"])],
    }
    change_in_pos(store, article, changes)

    other_store = local.stores["sainte-eulalie"]
    change_in_pos(other_store, article, {"category_id": "unknown-category"})
    return (
        f"nom, prix, catégorie et TVA modifiés dans la caisse de {store.name},"
        f" catégorie inconnue du dashboard dans celle de {other_store.name}"
    )


def deleted(local: Local, article: MongoDocument) -> str:
    # As Tactill does: a deleted article is only marked as deprecated
    store = local.stores["angouleme"]
    change_in_pos(store, article, {"deprecated": True})
    return f"supprimé dans la caisse de {store.name}"


def orphan(local: Local, article: MongoDocument) -> str:
    # A copy of the article, created by hand in the POS: no article of the app is
    # linked to it (the article itself is left as it is). It keeps the category of
    # the article, a category of the app: it is listed
    store = local.stores["pessac"]
    pos_id = article["store_mapping"][store.id]["pos"]["raw"]["id"]
    raw = store.pos["articles"].find_one({"id": pos_id}, projection={"_id": False})
    assert raw is not None
    store.pos["articles"].insert_one(raw | {"id": str(ObjectId())})
    return f"créé une seconde fois, à la main, dans la caisse de {store.name}"


def not_created(local: Local, article: MongoDocument) -> str:
    store = local.stores["sainte-eulalie"]
    pos_id = article["store_mapping"][store.id]["pos"]["raw"]["id"]
    store.pos["articles"].delete_one({"id": pos_id})
    change_in_app(local, store, article, {"status": "not_created", "raw": None})
    return f"absent de la caisse de {store.name}"


def out_of_sync(local: Local, article: MongoDocument) -> str:
    # The new price was kept by the app, the POS still has the old one
    store = local.stores["angouleme"]
    new_price = round(article["store_mapping"][store.id]["pos"]["price"] + 1, 2)
    change_in_app(local, store, article, {"status": "out_of_sync", "price": new_price})
    return f"échec de mise à jour dans la caisse de {store.name}"


CASES: list[Callable[[Local, MongoDocument], str]] = [
    drifted,
    deleted,
    orphan,
    not_created,
    out_of_sync,
]


def is_usable(local: Local, article: MongoDocument) -> bool:
    """True if the article is synced in every store, and still in each POS."""
    for store in local.stores.values():
        store_article = article["store_mapping"].get(store.id)
        if store_article is None:
            return False
        pos_article = store_article["pos"]
        if pos_article["status"] != "synced":
            return False

        raw = store.pos["articles"].find_one({"id": pos_article["raw"]["id"]})
        if raw is None:
            return False
        if raw["deprecated"]:
            return False

    return True


def pick_articles(local: Local, count: int) -> list[MongoDocument]:
    articles = list(local.database["articles"].find())
    random.shuffle(articles)

    picked = []
    for article in articles:
        if is_usable(local, article):
            picked.append(article)
        if len(picked) == count:
            return picked

    raise RuntimeError(f"Only {len(picked)} synced articles: {count} needed")


def get_local(client: MongoClient[MongoDocument], database_name: str) -> Local:
    database = client[database_name]
    stores = {}
    for store in database["stores"].find():
        stores[store["slug"]] = Store(
            id=str(store["_id"]),
            name=store["name"],
            pos=client[get_fake_pos_database_name(store["slug"])],
        )

    return Local(database=database, stores=stores)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    settings = Settings(mongo_local=True)
    # Store ids are UUIDs: read as such, to match the keys of the store_mapping
    with MongoClient(settings.mongo_uri, uuidRepresentation="standard") as client:
        local = get_local(client, settings.mongo_database)
        articles = pick_articles(local, count=len(CASES))
        for case, article in zip(CASES, articles, strict=True):
            description = case(local, article)
            logger.info(f"{article['name']} ({article['category']}): {description}")

    logger.info('Done. Click "Synchroniser" to detect the changes made in the POS.')


if __name__ == "__main__":
    main()
