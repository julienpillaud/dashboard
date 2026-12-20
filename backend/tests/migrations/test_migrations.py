from cleanstack.mongo import MongoDocument
from pymongo.database import Database

from migrations import Migration, load_migrations, run_migrations


def build_migrations(calls: list[str]) -> list[Migration]:
    def first(database: Database[MongoDocument]) -> None:
        calls.append("first")

    def second(database: Database[MongoDocument]) -> None:
        calls.append("second")

    return [Migration(name="first", up=first), Migration(name="second", up=second)]


def test_runs_only_the_pending_migrations(database: Database[MongoDocument]) -> None:
    calls: list[str] = []
    database["migrations"].insert_one({"_id": "first"})

    run_migrations(database=database, migrations=build_migrations(calls))

    assert calls == ["second"]
    applied = database["migrations"].distinct("_id")
    assert sorted(applied) == ["first", "second"]


def test_runs_each_migration_once(database: Database[MongoDocument]) -> None:
    calls: list[str] = []
    migrations = build_migrations(calls)

    run_migrations(database=database, migrations=migrations)
    run_migrations(database=database, migrations=migrations)

    assert calls == ["first", "second"]


def test_loads_the_versions_in_order() -> None:
    migrations = load_migrations()

    names = []
    for migration in migrations:
        names.append(migration.name)
    assert names == [
        "001_2026_12_20_move_pos_api_key",
        "002_2026_12_20_add_article_status",
        "003_2026_12_20_wrap_store_mapping",
        "004_2026_12_20_remove_pos_store_name",
    ]
