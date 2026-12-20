import logging

from cleanstack.mongo import MongoDocument
from pymongo.database import Database

logger = logging.getLogger("migrations")


def up(database: Database[MongoDocument]) -> None:
    """Articles get a status: visible or hidden.

    Every article is hidden for now: the real status is read from the online shop later.
    """
    result = database["articles"].update_many(
        filter={"status": {"$exists": False}},
        update={"$set": {"status": "hidden"}},
    )
    logger.info(f"articles: status set in {result.modified_count} articles")
