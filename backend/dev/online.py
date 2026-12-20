import argparse
import asyncio
import getpass
import logging

import httpx2
from wizishop import AsyncWiziShopClient

from app.core.context import Context
from app.core.settings import Settings
from app.domain.articles.entities.online import RawOnlineArticle
from app.domain.stores.entities import Store
from app.infrastructure.fake_online_shop.manager import (
    get_fake_online_shop_database_name,
)
from app.infrastructure.mongo.resource import MongoResource
from app.infrastructure.mongo.uow import MongoUnitOfWork
from app.infrastructure.tactill.factory import TactillClientFactory
from app.infrastructure.wizishop.manager import WizishopManager
from scripts.online import link_articles

logger = logging.getLogger("dev.online")


async def read_online_shop(
    http_client: httpx2.AsyncClient,
    username: str,
    password: str,
) -> list[RawOnlineArticle]:
    # Read only: the local copy never writes to the real online shop
    client = await AsyncWiziShopClient.create(
        username=username,
        password=password,
        http_client=http_client,
    )
    manager = WizishopManager(client=client)
    return await manager.get_articles()


async def set_online_shop(context: Context, /, store: Store, username: str) -> None:
    # As in production, but without the password: never used in the local copy
    online_shop = {"username": username, "password": ""}
    await context.database["stores"].update_one(
        filter={"_id": store.id},
        update={"$set": {"online_shop": online_shop}},
    )


async def seed_fake_online_shop(
    context: Context,
    /,
    store: Store,
    raws: list[RawOnlineArticle],
) -> None:
    # The fake online shop of the store starts as the real one
    database_name = get_fake_online_shop_database_name(store.slug)
    await context.resource.client.drop_database(database_name)

    documents = []
    for raw in raws:
        document = raw.model_dump()
        documents.append(document)
    collection = context.resource.client[database_name]["articles"]
    if documents:
        await collection.insert_many(documents)
    logger.info(f"{database_name}: {len(documents)} articles")


async def fill_online_shop(store_slug: str, username: str, password: str) -> None:
    """Link the local articles to the real online shop, and fill the fake one.

    Temporary, run once after just db-local:
    uv run python -m dev.online <store slug> <Wizishop username>
    The password is asked, never stored. To delete once production is linked
    (scripts.online): db-local then copies the linked articles.
    """
    settings = Settings(mongo_local=True)
    http_client = httpx2.AsyncClient(timeout=settings.http_client_timeout)
    resource = await MongoResource.from_settings(settings)
    uow = MongoUnitOfWork(resource)
    tactill_factory = TactillClientFactory(http_client=http_client)
    context = Context(
        uow=uow,
        tactill_factory=tactill_factory,
        http_client=http_client,
    )
    try:
        store = await context.store_repository.get_by_slug(slug=store_slug)
        if store is None:
            raise SystemExit(f"Unknown store '{store_slug}'")

        if store.online_shop is None:
            await set_online_shop(context, store=store, username=username)

        raws = await read_online_shop(
            http_client=http_client,
            username=username,
            password=password,
        )
        await link_articles(context, store=store, raws=raws, dry_run=False)
        await seed_fake_online_shop(context, store=store, raws=raws)
    finally:
        await http_client.aclose()
        await resource.release()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    parser = argparse.ArgumentParser()
    parser.add_argument("store", help="slug of the store, e.g. pessac")
    parser.add_argument("username", help="Wizishop username")
    args = parser.parse_args()
    password = getpass.getpass("Wizishop password: ")

    coroutine = fill_online_shop(
        store_slug=args.store,
        username=args.username,
        password=password,
    )
    asyncio.run(coroutine)


if __name__ == "__main__":
    main()
