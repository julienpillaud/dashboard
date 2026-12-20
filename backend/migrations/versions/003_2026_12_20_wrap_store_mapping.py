import logging

from cleanstack.mongo import MongoDocument
from pymongo.database import Database

logger = logging.getLogger("migrations")

# Left as it is if already under "pos"
WRAPPED_STORE = {
    "k": "$$store.k",
    "v": {
        "$cond": [
            {"$ifNull": ["$$store.v.pos", False]},
            "$$store.v",
            {"pos": "$$store.v"},
        ]
    },
}


def up(database: Database[MongoDocument]) -> None:
    """In each store of an article, the POS article moves under "pos".

    Before: {"store_mapping": {"<store id>": {"price": ..., "status": ..., "raw": ...}}}
    After: {"store_mapping": {"<store id>": {"pos": {"price": ..., ...}}}}
    Next to it, a store can have the article of its online shop.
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
                                "in": WRAPPED_STORE,
                            }
                        }
                    }
                }
            }
        ],
    )
    logger.info(f"articles: store mapping wrapped in {result.modified_count} articles")
