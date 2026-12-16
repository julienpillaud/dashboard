"""Create one case of each POS anomaly in the local data (used with POS_MODE=fake).

Run after just db-local, once the real anomalies are fixed. Each case is made
on a different article, picked at random among the synced ones, and printed
so it can be found in the anomalies tab. Then click "Synchroniser": the drifts
are detected, the other statuses are already set.

Only the local database and the fake POS of each store are changed: the
settings always point to the local MongoDB here (mongo_local=True).
Usage: just anomalies
"""

import logging
import random
from collections.abc import Callable
from typing import NamedTuple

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
    pos_id = article["store_mapping"][store.id]["raw"]["id"]
    store.pos["articles"].update_one({"id": pos_id}, {"$set": changes})


def change_in_app(
    local: Local,
    store: Store,
    article: MongoDocument,
    changes: MongoDocument,
) -> None:
    # As if left so by a POS call that failed
    store_changes = {f"store_mapping.{store.id}.{k}": v for k, v in changes.items()}
    local.database["articles"].update_one(
        {"_id": article["_id"]}, {"$set": store_changes}
    )


def pos_price(store: Store, article: MongoDocument) -> float:
    return float(article["store_mapping"][store.id]["raw"]["full_price"])


def name_changed(local: Local, article: MongoDocument) -> str:
    store = local.stores["pessac"]
    change_in_pos(store, article, {"name": f"{article['name']} (caisse)"})
    return f"nom modifié dans la caisse de {store.name}"


def price_changed(local: Local, article: MongoDocument) -> str:
    store = local.stores["angouleme"]
    change_in_pos(store, article, {"full_price": pos_price(store, article) + 1})
    return f"prix modifié dans la caisse de {store.name}"


def category_changed(local: Local, article: MongoDocument) -> str:
    store = local.stores["pessac"]
    current_id = article["store_mapping"][store.id]["raw"]["category_id"]
    other_ids = []
    for category in local.database["categories"].find():
        pos_category = category["store_mapping"].get(store.id)
        if pos_category is not None and pos_category["id"] != current_id:
            other_ids.append(pos_category["id"])

    change_in_pos(store, article, {"category_id": random.choice(other_ids)})
    return f"catégorie modifiée dans la caisse de {store.name}"


def tax_changed(local: Local, article: MongoDocument) -> str:
    store = local.stores["pessac"]
    current_ids = article["store_mapping"][store.id]["raw"]["taxes"]
    other_ids = []
    for tax in local.database["taxes"].find():
        pos_tax = tax["store_mapping"].get(store.id)
        if pos_tax is not None and pos_tax["id"] not in current_ids:
            other_ids.append(pos_tax["id"])

    change_in_pos(store, article, {"taxes": [random.choice(other_ids)]})
    return f"TVA modifiée dans la caisse de {store.name}"


def category_unknown(local: Local, article: MongoDocument) -> str:
    store = local.stores["pessac"]
    change_in_pos(store, article, {"category_id": "unknown-category"})
    return f"catégorie inconnue du dashboard dans la caisse de {store.name}"


def several_fields_changed(local: Local, article: MongoDocument) -> str:
    store = local.stores["pessac"]
    changes = {
        "name": f"{article['name']} (caisse)",
        "full_price": pos_price(store, article) + 1,
    }
    change_in_pos(store, article, changes)
    return f"nom et prix modifiés dans la caisse de {store.name}"


def drift_in_two_stores(local: Local, article: MongoDocument) -> str:
    stores = [local.stores["pessac"], local.stores["sainte-eulalie"]]
    for store in stores:
        change_in_pos(store, article, {"full_price": pos_price(store, article) + 1})
    return f"prix modifié dans les caisses de {stores[0].name} et {stores[1].name}"


def not_created(local: Local, article: MongoDocument) -> str:
    store = local.stores["sainte-eulalie"]
    pos_id = article["store_mapping"][store.id]["raw"]["id"]
    store.pos["articles"].delete_one({"id": pos_id})
    change_in_app(local, store, article, {"status": "not_created", "raw": None})
    return f"absent de la caisse de {store.name}"


def out_of_sync(local: Local, article: MongoDocument) -> str:
    # The new price was kept by the app, the POS still has the old one
    store = local.stores["angouleme"]
    new_price = round(article["store_mapping"][store.id]["price"] + 1, 2)
    change_in_app(local, store, article, {"status": "out_of_sync", "price": new_price})
    return f"échec de mise à jour dans la caisse de {store.name}"


CASES: list[Callable[[Local, MongoDocument], str]] = [
    name_changed,
    price_changed,
    category_changed,
    tax_changed,
    category_unknown,
    several_fields_changed,
    drift_in_two_stores,
    not_created,
    out_of_sync,
]


def is_usable(local: Local, article: MongoDocument) -> bool:
    """True if the article is synced in every store, and read by the synchronization.

    The synchronization only reads the articles in stock with a price and a stock
    (as Tactill): a change on another one would never be seen.
    """
    for store in local.stores.values():
        pos_article = article["store_mapping"].get(store.id)
        if pos_article is None or pos_article["status"] != "synced":
            return False

        raw = store.pos["articles"].find_one({"id": pos_article["raw"]["id"]})
        if raw is None:
            return False
        if raw["deprecated"] or not raw["in_stock"]:
            return False
        if raw["full_price"] is None or raw["stock_quantity"] is None:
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
