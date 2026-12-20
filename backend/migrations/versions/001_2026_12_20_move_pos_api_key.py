import logging

from cleanstack.mongo import MongoDocument
from pymongo.database import Database

logger = logging.getLogger("migrations")


def up(database: Database[MongoDocument]) -> None:
    """The settings of the POS of a store are grouped under "pos".

    Before: {"pos_api_key": "..."}
    After: {"pos": {"api_key": "..."}}
    Next to it, a store can have the settings of its online shop.
    """
    result = database["stores"].update_many(
        filter={"pos_api_key": {"$exists": True}},
        update=[
            {"$set": {"pos": {"api_key": "$pos_api_key"}}},
            {"$unset": "pos_api_key"},
        ],
    )
    logger.info(f"stores: POS API key moved in {result.modified_count} stores")
