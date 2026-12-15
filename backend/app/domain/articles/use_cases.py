import asyncio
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

from app.domain.articles.entities import (
    Article,
    ArticleInput,
    ArticleSynchronizationResult,
)
from app.domain.articles.pos import fetch_pos_articles, push_to_pos
from app.domain.articles.references import (
    get_article_references,
    get_current_store_prices,
    get_store_prices,
)
from app.domain.context import ContextProtocol
from app.domain.exceptions import NotFoundError
from app.domain.stores.use_cases import get_stores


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
    references = await get_article_references(
        context,
        category=data.category,
        tax_rate=data.tax_rate,
    )
    store_prices = get_store_prices(stores=references.stores, prices=data.prices)

    current_time = datetime.datetime.now(datetime.UTC)
    article = Article(
        id=uuid.uuid7(),
        name=data.name,
        category=data.category,
        total_cost=data.total_cost,
        tax_rate=data.tax_rate,
        distributor=data.distributor,
        details=data.details,
        created_at=current_time,
        updated_at=current_time,
    )

    # Not in any POS yet: created in every store
    await push_to_pos(
        context,
        article=article,
        references=references,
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

    references = await get_article_references(
        context,
        category=data.category,
        tax_rate=data.tax_rate,
    )
    store_prices = get_store_prices(stores=references.stores, prices=data.prices)

    # Before apply_input: compares the new values with the current ones
    has_pos_changes = article.has_pos_changes(data)

    # Before push_to_pos: the POS gets the new values of the article
    article.apply_input(data=data, current_time=datetime.datetime.now(datetime.UTC))

    await push_to_pos(
        context,
        article=article,
        references=references,
        store_prices=store_prices,
        has_pos_changes=has_pos_changes,
    )

    await context.article_repository.update(article)
    return article


async def restore_pos_articles(
    context: ContextProtocol,
    /,
    article_id: EntityId,
) -> Article:
    """Make the POS of every store match the article, as it is in the database.

    Creates it where it is missing, sends it again where the last update failed,
    and calls nothing where the POS is up to date. The article itself is not
    changed (no new values, same updated_at): only its POS statuses.
    """
    article = await context.article_repository.get_by_id(article_id)
    if not article:
        raise NotFoundError(f"Article '{article_id}' not found")

    references = await get_article_references(
        context,
        category=article.category,
        tax_rate=article.tax_rate,
    )
    store_prices = get_current_store_prices(article=article, stores=references.stores)

    # Nothing changed in the app: only the stores with an issue are called
    await push_to_pos(
        context,
        article=article,
        references=references,
        store_prices=store_prices,
        has_pos_changes=False,
    )

    await context.article_repository.update(article)
    return article


async def synchronize_articles(
    context: ContextProtocol,
    /,
) -> ArticleSynchronizationResult:
    stores = await get_stores(context)
    results = await asyncio.gather(
        *(fetch_pos_articles(context, store=store) for store in stores)
    )

    failed_stores = []
    raws_by_store = {}
    for store, result in zip(stores, results, strict=True):
        if result is None:
            failed_stores.append(store.slug)
            continue

        raws_by_store[str(store.id)] = {raw.id: raw for raw in result}

    articles = await context.article_repository.get_all(
        pagination=Pagination(size=3000)
    )
    updated_articles = []
    for article in articles.items:
        updated_raws = {}
        for store_id, pos_article in article.store_mapping.items():
            if pos_article.raw is None:
                continue

            raw = raws_by_store.get(store_id, {}).get(pos_article.raw.id)
            if raw is None:
                continue

            if pos_article.raw != raw:
                updated_raws[store_id] = raw

        if updated_raws:
            article.synchronize_store_mapping(updated_raws)
            updated_articles.append(article)

    await context.article_repository.update_many(updated_articles)
    return ArticleSynchronizationResult(
        updated=len(updated_articles),
        failed_stores=failed_stores,
    )
