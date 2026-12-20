import datetime
import importlib.util
import logging
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from cleanstack.mongo import MongoDocument
from pymongo.database import Database

logger = logging.getLogger("migrations")

VERSIONS_PATH = Path(__file__).parent / "versions"


class Migration(NamedTuple):
    name: str
    up: Callable[[Database[MongoDocument]], None]


def load_migration(path: Path) -> Migration:
    # The file names start with a number: they cannot be imported by name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return Migration(name=path.stem, up=module.up)


def load_migrations(directory: Path = VERSIONS_PATH) -> list[Migration]:
    migrations = []
    paths = sorted(directory.glob("*.py"))
    for path in paths:
        migrations.append(load_migration(path))
    return migrations


def get_pending(
    database: Database[MongoDocument],
    migrations: list[Migration],
) -> list[Migration]:
    applied_names = database["migrations"].distinct("_id")
    applied = set(applied_names)
    pending = []
    for migration in migrations:
        if migration.name not in applied:
            pending.append(migration)
    return pending


def run_migrations(
    database: Database[MongoDocument],
    migrations: list[Migration],
) -> None:
    for migration in get_pending(database=database, migrations=migrations):
        logger.info(f"Running {migration.name}")
        migration.up(database)
        database["migrations"].insert_one(
            document={
                "_id": migration.name,
                "applied_at": datetime.datetime.now(datetime.UTC),
            }
        )
