from cleanstack.mongo import MongoDocument
from pymongo.database import Database

from migrations import VERSIONS_PATH, Migration, load_migration

POS_ARTICLE = {"store_name": "Store", "price": 10.5, "status": "synced", "raw": None}


def get_migration(name: str) -> Migration:
    return load_migration(VERSIONS_PATH / f"{name}.py")


def test_move_pos_api_key(database: Database[MongoDocument]) -> None:
    migration = get_migration("001_2026_12_20_move_pos_api_key")
    database["stores"].insert_one({"_id": "store", "pos_api_key": "key"})

    migration.up(database)
    # Run again: already moved, left as it is
    migration.up(database)

    store = database["stores"].find_one({"_id": "store"})
    assert store == {"_id": "store", "pos": {"api_key": "key"}}


def test_add_article_status(database: Database[MongoDocument]) -> None:
    migration = get_migration("002_2026_12_20_add_article_status")
    database["articles"].insert_many(
        [{"_id": "without"}, {"_id": "visible", "status": "visible"}]
    )

    migration.up(database)

    without = database["articles"].find_one({"_id": "without"})
    visible = database["articles"].find_one({"_id": "visible"})
    assert without is not None
    assert without["status"] == "hidden"
    # Already set: left as it is
    assert visible is not None
    assert visible["status"] == "visible"


def test_wrap_store_mapping(database: Database[MongoDocument]) -> None:
    migration = get_migration("003_2026_12_20_wrap_store_mapping")
    database["articles"].insert_one(
        {"_id": "article", "store_mapping": {"store_1": POS_ARTICLE}}
    )

    migration.up(database)
    # Run again: already wrapped, left as it is
    migration.up(database)

    article = database["articles"].find_one({"_id": "article"})
    assert article is not None
    assert article["store_mapping"] == {"store_1": {"pos": POS_ARTICLE}}


def test_remove_pos_store_name(database: Database[MongoDocument]) -> None:
    migration = get_migration("004_2026_12_20_remove_pos_store_name")
    online_shop = {"status": "synced", "raw": None}
    database["articles"].insert_one(
        {
            "_id": "article",
            "store_mapping": {
                "store_1": {"pos": POS_ARTICLE, "online_shop": online_shop},
            },
        }
    )

    migration.up(database)
    # Run again: already removed, left as it is
    migration.up(database)

    article = database["articles"].find_one({"_id": "article"})
    assert article is not None
    assert article["store_mapping"] == {
        "store_1": {
            "pos": {"price": 10.5, "status": "synced", "raw": None},
            "online_shop": online_shop,
        }
    }
