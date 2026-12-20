"""Prepare the local databases: a copy of the remote one, the fake POS and online shops.

1. Copy the remote database into the local MongoDB (documents and indexes).
   The remote database is the one described in backend/.env (MONGO_USER,
   MONGO_PASSWORD, MONGO_HOST or LEGACY_URI), whatever the value of MONGO_LOCAL.
   The local database (same name) is replaced.
2. Run the pending migrations: the copy follows the code, even before the
   remote database is migrated.
3. Remove the Tactill API keys and the online shop passwords: the local copy
   can never reach the real POS or the real online shop.
4. Fill the fake POS of each store from it (see dev.seed_fake_pos).
5. Fill the fake online shop of each store from it (see dev.online).

Run it again to start over from a clean state (after simulating changes).
Usage: just db-local (starts the local MongoDB container first)
"""

import logging

from bson.binary import UuidRepresentation
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument
from pymongo import MongoClient
from pymongo.database import Database

from app.core.settings import Settings
from dev.online import seed_fake_online_shops
from dev.seed_fake_pos import seed_fake_pos
from migrations import load_migrations, run_migrations

logger = logging.getLogger("dev.db_local")

# Documents are copied as raw BSON: no decoding, so no type is altered
RAW_CODEC_OPTIONS = CodecOptions(document_class=RawBSONDocument)
INDEX_META_FIELDS = {"key", "v", "ns"}
# The migrations read documents as the app does
MIGRATION_CODEC_OPTIONS = CodecOptions(uuid_representation=UuidRepresentation.STANDARD)


def copy_collection(
    source: Database[RawBSONDocument],
    target: Database[RawBSONDocument],
    name: str,
) -> None:
    source_collection = source.get_collection(name, codec_options=RAW_CODEC_OPTIONS)
    target_collection = target.get_collection(name, codec_options=RAW_CODEC_OPTIONS)

    documents = list(source_collection.find())
    if documents:
        target_collection.insert_many(documents)

    indexes = list(source_collection.list_indexes())
    for index in indexes:
        if index["name"] == "_id_":  # always created by MongoDB
            continue
        options = {k: v for k, v in index.items() if k not in INDEX_META_FIELDS}
        target_collection.create_index(list(index["key"].items()), **options)

    logger.info(f"{name}: {len(documents)} documents, {len(indexes)} indexes")


def remove_pos_api_keys(database: Database[RawBSONDocument]) -> None:
    # The local copy must never reach the real POS
    result = database["stores"].update_many({}, {"$set": {"pos.api_key": ""}})
    logger.info(f"stores: Tactill API key removed from {result.matched_count} stores")


def remove_online_shop_passwords(database: Database[RawBSONDocument]) -> None:
    # The local copy must never reach the real online shop
    result = database["stores"].update_many(
        {"online_shop": {"$ne": None}},
        {"$set": {"online_shop.password": ""}},
    )
    logger.info(
        f"stores: online shop password removed from {result.matched_count} stores"
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    remote_settings = Settings(mongo_local=False)
    local_settings = Settings(mongo_local=True)
    if remote_settings.mongo_uri == local_settings.mongo_uri:
        raise SystemExit("The remote database is the local one: nothing to copy")

    database_name = remote_settings.mongo_database
    with (
        MongoClient(remote_settings.mongo_uri) as remote_client,
        MongoClient(local_settings.mongo_uri) as local_client,
    ):
        source = remote_client.get_database(
            database_name, codec_options=RAW_CODEC_OPTIONS
        )
        target = local_client.get_database(
            database_name, codec_options=RAW_CODEC_OPTIONS
        )

        logger.info(f"Copying database '{database_name}' to the local MongoDB...")
        local_client.drop_database(database_name)
        for name in sorted(source.list_collection_names()):
            if not name.startswith("system."):
                copy_collection(source, target, name)

        # Before removing the keys: a migration can move them
        migrated = local_client.get_database(
            database_name, codec_options=MIGRATION_CODEC_OPTIONS
        )
        run_migrations(database=migrated, migrations=load_migrations())

        remove_pos_api_keys(target)
        remove_online_shop_passwords(target)
        seed_fake_pos(local_client, database_name)
        seed_fake_online_shops(local_client, database_name)

    logger.info("Done. Use it with MONGO_LOCAL=true and POS_MODE=fake")


if __name__ == "__main__":
    main()
