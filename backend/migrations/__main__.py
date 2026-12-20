import argparse
import logging

from cleanstack.mongo import MongoDocument
from pymongo import MongoClient

from app.core.settings import Settings
from migrations import get_pending, load_migrations, run_migrations

logger = logging.getLogger("migrations")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    parser = argparse.ArgumentParser()
    parser.add_argument("--prod", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    settings = Settings(mongo_local=not args.prod)
    target = "production" if args.prod else "local"
    client: MongoClient[MongoDocument] = MongoClient(
        host=settings.mongo_uri,
        uuidRepresentation="standard",
    )
    with client:
        database = client[settings.mongo_database]
        logger.info(f"Database '{settings.mongo_database}' ({target})")

        migrations = load_migrations()
        pending = get_pending(database=database, migrations=migrations)
        if not pending:
            logger.info("Up to date: nothing to run")
            return

        if args.dry_run:
            for migration in pending:
                logger.info(f"To run: {migration.name}")
            return

        run_migrations(database=database, migrations=migrations)

    logger.info("Done")


if __name__ == "__main__":
    main()
