import argparse
import asyncio
import logging
from dataclasses import dataclass

import httpx2
from cleanstack import Pagination

from app.core.context import Context
from app.core.settings import Settings
from app.domain.articles.entities.articles import MAX_ARTICLES, Article, ArticleStatus
from app.domain.articles.entities.online import OnlineArticle, RawOnlineArticle
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.online import get_article_status, get_online_sku
from app.domain.stores.entities import Store
from app.infrastructure.mongo.resource import MongoResource
from app.infrastructure.mongo.uow import MongoUnitOfWork
from app.infrastructure.tactill.factory import TactillClientFactory

logger = logging.getLogger("scripts.online")


@dataclass
class LinkCounts:
    linked: int = 0
    visible: int = 0
    hidden: int = 0
    not_found: int = 0
    # Not in the store, or already linked
    skipped: int = 0


def link_online_article(
    article: Article,
    store_id: str,
    raws_by_sku: dict[str, RawOnlineArticle],
) -> None:
    """First link of an article to the online shop of a store (done once).

    Found by its sku: linked, and the status of the article is taken from the
    online shop (afterwards, the app decides it). Not found: to be created.
    The article is changed, not saved.
    """
    store_article = article.store_mapping[store_id]
    sku = get_online_sku(article=article)
    raw = raws_by_sku.get(sku)
    if raw is None:
        store_article.online_shop = OnlineArticle(status=SyncStatus.NOT_CREATED)
        return

    store_article.online_shop = OnlineArticle(status=SyncStatus.SYNCED, raw=raw)
    article.status = get_article_status(raw=raw)


async def link_articles(
    context: Context,
    /,
    store: Store,
    raws: list[RawOnlineArticle],
    dry_run: bool,
) -> None:
    """Link once every article of a store to its product in the online shop.

    raws: the products of the online shop of the store
    The articles are saved unless dry_run.
    """
    store_id = str(store.id)
    raws_by_sku: dict[str, RawOnlineArticle] = {}
    for raw in raws:
        raws_by_sku[raw.sku] = raw
    logger.info(f"Online shop of {store.name}: {len(raws)} products")

    pagination = Pagination(size=MAX_ARTICLES)
    result = await context.article_repository.get_all(pagination=pagination)

    counts = LinkCounts()
    linked_articles = []
    for article in result.items:
        store_article = article.store_mapping.get(store_id)
        # Not in this store, or already linked: left as it is
        if store_article is None or store_article.online_shop is not None:
            counts.skipped += 1
            continue

        link_online_article(article=article, store_id=store_id, raws_by_sku=raws_by_sku)
        linked_articles.append(article)

        online_article = store_article.online_shop
        assert online_article is not None
        if online_article.status != SyncStatus.SYNCED:
            counts.not_found += 1
            logger.warning(f"Not in the online shop: {article.name}")
            continue

        counts.linked += 1
        if article.status == ArticleStatus.VISIBLE:
            counts.visible += 1
        else:
            counts.hidden += 1

    logger.info(
        f"Linked: {counts.linked} ({counts.visible} visible, {counts.hidden} hidden),"
        f" not found: {counts.not_found}, skipped: {counts.skipped}"
    )
    if dry_run:
        logger.info("Dry run: nothing saved")
        return

    await context.article_repository.update_many(linked_articles)
    logger.info(f"Saved: {len(linked_articles)} articles")


async def run(store_slug: str, prod: bool, dry_run: bool) -> None:
    settings = Settings(mongo_local=not prod)
    target = "production" if prod else "local"
    logger.info(f"Database '{settings.mongo_database}' ({target})")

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

        manager = await context.get_online_shop_manager(store=store)
        raws = await manager.get_articles()
        await link_articles(context, store=store, raws=raws, dry_run=dry_run)
    finally:
        await http_client.aclose()
        await resource.release()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    parser = argparse.ArgumentParser()
    parser.add_argument("store", help="slug of the store, e.g. pessac")
    parser.add_argument("--prod", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    coroutine = run(store_slug=args.store, prod=args.prod, dry_run=args.dry_run)
    asyncio.run(coroutine)


if __name__ == "__main__":
    main()
