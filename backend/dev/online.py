import logging

from bson.binary import UuidRepresentation
from bson.codec_options import CodecOptions
from cleanstack.mongo import MongoDocument
from pymongo import MongoClient

from app.infrastructure.fake_online_shop.manager import (
    FAKE_ONLINE_SHOP_DATABASE_PREFIX,
    get_fake_online_shop_database_name,
)

logger = logging.getLogger("dev.online")

# Store ids are UUIDs: read as such, to match the keys of the store_mapping
STORE_CODEC_OPTIONS = CodecOptions(uuid_representation=UuidRepresentation.STANDARD)


def seed_fake_online_shops(
    client: MongoClient[MongoDocument],
    database_name: str,
) -> None:
    """Fill the fake online shop of each store from the local database.

    The articles keep the last copy received from the online shop of each store
    (store_mapping.<store id>.online_shop.raw): each fake online shop
    (fake_online_shop_pessac...) is replaced with these copies, so both start
    consistent. Run at the end of dev.db_local (just db-local).
    """
    source = client[database_name]

    logger.info(f"Filling the fake online shop of each store from '{database_name}'...")
    # Remove every fake online shop, including the ones of stores that no longer
    # exist or no longer have one
    for name in client.list_database_names():
        if name.startswith(FAKE_ONLINE_SHOP_DATABASE_PREFIX):
            client.drop_database(name)

    # One fake online shop database per store with an online shop, by store id
    stores = source.get_collection("stores", codec_options=STORE_CODEC_OPTIONS)
    targets = {}
    for store in stores.find({"online_shop": {"$ne": None}}, {"slug": 1}):
        database = client[get_fake_online_shop_database_name(store["slug"])]
        targets[str(store["_id"])] = database

    raws_by_store: dict[str, list[MongoDocument]] = {}
    for article in source["articles"].find({}, {"store_mapping": 1}):
        for store_id, store_article in article["store_mapping"].items():
            online_article = store_article.get("online_shop")
            if online_article is not None and online_article["raw"] is not None:
                raws_by_store.setdefault(store_id, []).append(online_article["raw"])

    for store_id, target in targets.items():
        raws = raws_by_store.get(store_id, [])
        if raws:
            target["articles"].insert_many(raws)
        logger.info(f"{target.name}.articles: {len(raws)} documents")
