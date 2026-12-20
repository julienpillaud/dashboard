import datetime
import uuid

from cleanstack import (
    EntityId,
    FilterEntity,
    PaginatedResponse,
    Pagination,
    SortEntity,
    SortOrder,
)

from app.domain.articles.entities.articles import (
    MAX_ARTICLES,
    Article,
    ArticleInput,
    ArticleStatus,
)
from app.domain.articles.entities.pos import (
    StorePosDifferences,
)
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.online import push_online_stocks
from app.domain.articles.pos import (
    describe_pos_differences,
    fetch_pos_snapshot,
    find_orphans,
    pull_from_pos,
    push_to_pos,
)
from app.domain.articles.references import (
    get_current_store_prices,
    get_references,
    get_store_prices,
)
from app.domain.context import ContextProtocol
from app.domain.exceptions import NotFoundError
from app.domain.logger import logger


async def get_articles(
    context: ContextProtocol,
    /,
    search: str | None = None,
    filters: list[FilterEntity] | None = None,
    pagination: Pagination | None = None,
) -> PaginatedResponse[Article]:
    return await context.article_repository.get_all(
        search=search,
        filters=filters,
        sort=[
            SortEntity(field="category", order=SortOrder.ASC),
            SortEntity(field="name", order=SortOrder.ASC),
        ],
        pagination=pagination,
    )


async def create_article(
    context: ContextProtocol,
    /,
    data: ArticleInput,
) -> Article:
    references = await get_references(context)
    article_references = references.get_article_references(
        category=data.category,
        tax_rate=data.tax_rate,
    )
    store_prices = get_store_prices(
        stores=article_references.stores,
        prices=data.prices,
    )

    current_time = datetime.datetime.now(datetime.UTC)
    article = Article(
        id=uuid.uuid7(),
        name=data.name,
        category=data.category,
        total_cost=data.total_cost,
        tax_rate=data.tax_rate,
        distributor=data.distributor,
        details=data.details,
        status=ArticleStatus.HIDDEN,
        created_at=current_time,
        updated_at=current_time,
    )

    # Not in any POS yet: created in every store
    await push_to_pos(
        context,
        article=article,
        references=article_references,
        store_prices=store_prices,
        has_pos_changes=True,
    )

    await context.article_repository.save(article)
    return article


async def update_article(
    context: ContextProtocol,
    /,
    article_id: EntityId,
    data: ArticleInput,
) -> Article:
    article = await context.article_repository.get_by_id(article_id)
    if not article:
        raise NotFoundError(f"Article '{article_id}' not found")

    references = await get_references(context)
    article_references = references.get_article_references(
        category=data.category,
        tax_rate=data.tax_rate,
    )
    store_prices = get_store_prices(
        stores=article_references.stores,
        prices=data.prices,
    )

    # Before apply_input: compares the new values with the current ones
    has_pos_changes = article.has_pos_changes(data)

    # Before push_to_pos: the POS gets the new values of the article
    article.apply_input(data=data, current_time=datetime.datetime.now(datetime.UTC))

    await push_to_pos(
        context,
        article=article,
        references=article_references,
        store_prices=store_prices,
        has_pos_changes=has_pos_changes,
    )

    await context.article_repository.update(article)
    return article


async def update_pos_articles(
    context: ContextProtocol,
    /,
    article_id: EntityId,
) -> Article:
    article = await context.article_repository.get_by_id(article_id)
    if not article:
        raise NotFoundError(f"Article '{article_id}' not found")

    references = await get_references(context)
    article_references = references.get_article_references(
        category=article.category,
        tax_rate=article.tax_rate,
    )
    store_prices = get_current_store_prices(
        article=article,
        stores=article_references.stores,
    )

    # No new values in the app: only the stores with an issue are called, and
    # their results are stored in the article
    await push_to_pos(
        context,
        article=article,
        references=article_references,
        store_prices=store_prices,
        has_pos_changes=False,
    )

    await context.article_repository.update(article)
    return article


async def get_pos_differences(
    context: ContextProtocol,
    /,
    article_id: EntityId,
) -> list[StorePosDifferences]:
    article = await context.article_repository.get_by_id(article_id)
    if not article:
        raise NotFoundError(f"Article '{article_id}' not found")

    references = await get_references(context)
    article_references = references.get_article_references(
        category=article.category,
        tax_rate=article.tax_rate,
    )

    store_differences = []
    for store in article_references.stores:
        # Changed by hand in the POS, or the last update failed: the POS has
        # other values than the dashboard
        status = article.store_mapping[str(store.id)].pos.status
        if status not in {SyncStatus.DRIFTED, SyncStatus.OUT_OF_SYNC}:
            continue

        differences = describe_pos_differences(
            article=article,
            store=store,
            references=references,
        )
        store_differences.append(
            StorePosDifferences(
                store_id=str(store.id),
                store_name=store.name,
                differences=differences,
            )
        )

    return store_differences


async def synchronize_articles(context: ContextProtocol, /) -> None:
    # Read every POS at once: a POS that does not answer is left out
    references = await get_references(context)
    pos_snapshot = await fetch_pos_snapshot(context, stores=references.stores)

    articles = await context.article_repository.get_all(
        pagination=Pagination(size=MAX_ARTICLES)
    )
    logger.info(f"Synchronization of {len(articles.items)} articles")

    # Store the raws read in each article: new stocks, drifts, deletions
    updated_articles = []
    for article in articles.items:
        changed = pull_from_pos(
            article=article,
            pos_snapshot=pos_snapshot,
            references=references,
        )
        if changed:
            updated_articles.append(article)

    # Only the articles that changed are saved
    await context.article_repository.update_many(updated_articles)
    logger.info(f"Articles saved: {len(updated_articles)}")

    # Articles created by hand in the POS. A POS that did not answer keeps its
    # last orphans
    for store in references.stores:
        if not pos_snapshot.has_answered(str(store.id)):
            continue
        current_orphans = await context.orphan_repository.get_store_orphans(
            store_id=store.id
        )
        orphans = find_orphans(
            store=store,
            articles=articles.items,
            references=references,
            pos_snapshot=pos_snapshot,
            current_orphans=current_orphans,
        )
        await context.orphan_repository.replace_store_orphans(
            store_id=store.id,
            orphans=orphans,
        )
        logger.info(f"Orphans of store {store.name}: {len(orphans)}")

    # The online shops get the stocks just read in the POS of their store
    for store in references.stores:
        if store.online_shop is None or not pos_snapshot.has_answered(str(store.id)):
            continue
        await push_online_stocks(context, store=store, articles=articles.items)
