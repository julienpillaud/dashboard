"""Fill the fake POS of each store from the local database (used with POS_MODE=fake).

The local database already holds a snapshot of each POS: the raws kept in the
store_mapping of articles, categories and taxes. Each store gets its own fake
POS database (fake_pos_pessac...), replaced, so both start consistent.

Run at the end of dev.db_local (just db-local).
"""

import logging

from bson.binary import UuidRepresentation
from bson.codec_options import CodecOptions
from cleanstack.mongo import MongoDocument
from pymongo import MongoClient
from pymongo.database import Database

from app.infrastructure.fake_pos.manager import (
    FAKE_POS_DATABASE_PREFIX,
    get_fake_pos_database_name,
)

logger = logging.getLogger("dev.seed_fake_pos")

# Store ids are UUIDs: read as such, to match the keys of the store_mapping
STORE_CODEC_OPTIONS = CodecOptions(uuid_representation=UuidRepresentation.STANDARD)


def get_raw(collection: str, mapping: MongoDocument) -> MongoDocument | None:
    # Articles keep their raw under "pos.raw" (None if the creation failed),
    # categories and taxes keep it directly
    if collection == "articles":
        return mapping["pos"]["raw"]
    return mapping


def seed_collection(
    source: Database[MongoDocument],
    targets: dict[str, Database[MongoDocument]],
    collection: str,
) -> None:
    documents_by_store: dict[str, list[MongoDocument]] = {}
    for document in source[collection].find({}, {"store_mapping": 1}):
        for store_id, mapping in document["store_mapping"].items():
            raw = get_raw(collection, mapping) if mapping else None
            if raw is not None:
                documents_by_store.setdefault(store_id, []).append(raw)

    for store_id, target in targets.items():
        documents = documents_by_store.get(store_id, [])
        if documents:
            target[collection].insert_many(documents)
        logger.info(f"{target.name}.{collection}: {len(documents)} documents")


def seed_fake_pos(client: MongoClient[MongoDocument], database_name: str) -> None:
    source = client[database_name]

    logger.info(f"Filling the fake POS of each store from '{database_name}'...")
    # Remove every fake POS, including the ones of stores that no longer exist
    for name in client.list_database_names():
        if name.startswith(FAKE_POS_DATABASE_PREFIX):
            client.drop_database(name)

    # One fake POS database per store, by store id
    stores = source.get_collection("stores", codec_options=STORE_CODEC_OPTIONS)
    targets = {}
    for store in stores.find({}, {"slug": 1}):
        targets[str(store["_id"])] = client[get_fake_pos_database_name(store["slug"])]

    for collection in ["articles", "categories", "taxes"]:
        seed_collection(source, targets, collection)
