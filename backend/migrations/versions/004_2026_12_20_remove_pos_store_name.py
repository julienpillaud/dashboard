import logging

from cleanstack.mongo import MongoDocument
from pymongo.database import Database

logger = logging.getLogger("migrations")

STORE_WITHOUT_NAME = {
    "k": "$$store.k",
    "v": {
        "$mergeObjects": [
            "$$store.v",
            {"pos": {"$unsetField": {"field": "store_name", "input": "$$store.v.pos"}}},
        ]
    },
}


def up(database: Database[MongoDocument]) -> None:
    """The POS article of a store no longer keeps the name of the store.

    Before: {"store_mapping": {"<store id>": {"pos": {"store_name": ..., ...}}}}
    After: {"store_mapping": {"<store id>": {"pos": {...}}}}
    The name is found with the store id, the key of the store mapping.
    """
    result = database["articles"].update_many(
        filter={},
        update=[
            {
                "$set": {
                    "store_mapping": {
                        "$arrayToObject": {
                            "$map": {
                                "input": {"$objectToArray": "$store_mapping"},
                                "as": "store",
                                "in": STORE_WITHOUT_NAME,
                            }
                        }
                    }
                }
            }
        ],
    )
    logger.info(f"articles: store name removed in {result.modified_count} articles")
