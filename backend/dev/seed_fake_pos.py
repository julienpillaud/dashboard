"""Fill the fake POS from the local database (used with POS_MODE=fake).

The local database already holds a snapshot of each POS: the raw entities kept
in the store_mapping of articles, categories and taxes. They are copied as-is
in the fake POS database, which is replaced, so both start consistent.

Usage (from backend/): uv run python -m dev.seed_fake_pos
Also run at the end of dev.db_copy.
"""

import logging

from cleanstack.mongo import MongoDocument
from pymongo import MongoClient
from pymongo.database import Database

from app.core.settings import Settings
from app.infrastructure.fake_pos.manager import FAKE_POS_DATABASE

logger = logging.getLogger("dev.seed_fake_pos")

# Collections whose documents have a store_mapping: {store_id: mapping}
# Articles keep their raw entity under "raw" (None if the creation failed),
# categories and taxes keep it directly
SOURCES = {
    "articles": lambda mapping: mapping["raw"],
    "categories": lambda mapping: mapping,
    "taxes": lambda mapping: mapping,
}


def seed_collection(
    source: Database[MongoDocument],
    target: Database[MongoDocument],
    name: str,
) -> None:
    get_raw = SOURCES[name]
    documents = []
    for document in source[name].find({}, {"store_mapping": 1}):
        for store_id, mapping in document["store_mapping"].items():
            raw = get_raw(mapping) if mapping else None
            if raw is not None:
                documents.append({"store_id": store_id, **raw})

    if documents:
        target[name].insert_many(documents)
    logger.info(f"{name}: {len(documents)} documents")


def seed_fake_pos(client: MongoClient[MongoDocument], database_name: str) -> None:
    source = client[database_name]
    target = client[FAKE_POS_DATABASE]

    logger.info(f"Filling the fake POS from database '{database_name}'...")
    client.drop_database(FAKE_POS_DATABASE)
    for name in SOURCES:
        seed_collection(source, target, name)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    settings = Settings(mongo_local=True)
    with MongoClient(settings.mongo_uri) as client:
        seed_fake_pos(client, settings.mongo_database)

    logger.info("Done.")


if __name__ == "__main__":
    main()
