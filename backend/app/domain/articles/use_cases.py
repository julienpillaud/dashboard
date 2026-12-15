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

from app.domain.articles.entities.articles import MAX_ARTICLES, Article, ArticleInput
from app.domain.articles.entities.pos import (
    ArticleSynchronizationResult,
    POSStatus,
    StorePosDifferences,
)
from app.domain.articles.pos import (
    describe_pos_differences,
    fetch_pos_snapshot,
    pull_from_pos,
    push_to_pos,
)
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


async def get_pos_differences(
    context: ContextProtocol,
    /,
    article_id: EntityId,
) -> list[StorePosDifferences]:
    """The fields changed by hand in the POS, for each store where it drifted.

    Other statuses have nothing to compare: their issue is known.
    """
    article = await context.article_repository.get_by_id(article_id)
    if not article:
        raise NotFoundError(f"Article '{article_id}' not found")

    references = await get_article_references(
        context,
        category=article.category,
        tax_rate=article.tax_rate,
    )
    categories = await context.category_repository.get_all()
    taxes = await context.tax_repository.get_all()

    store_differences = []
    for store in references.stores:
        if article.store_mapping[str(store.id)].status != POSStatus.DRIFTED:
            continue

        differences = describe_pos_differences(
            article=article,
            store=store,
            references=references,
            categories=categories,
            taxes=taxes,
        )
        store_differences.append(
            StorePosDifferences(
                store_id=str(store.id),
                store_name=store.name,
                differences=differences,
            )
        )

    return store_differences


async def synchronize_articles(
    context: ContextProtocol,
    /,
) -> ArticleSynchronizationResult:
    """Update each article with what the POS of each store has.

    The articles are found by their POS id. A POS that does not answer is
    reported, and an article missing from a POS is left as it is.
    A change made by hand in the POS is detected as a drift.
    """
    stores = await get_stores(context)
    pos_snapshot = await fetch_pos_snapshot(context, stores=stores)

    articles = await context.article_repository.get_all(
        pagination=Pagination(size=MAX_ARTICLES)
    )
    categories = await context.category_repository.get_all()
    categories_by_name = {category.name: category for category in categories}
    taxes = await context.tax_repository.get_all()
    taxes_by_rate = {tax.rate: tax for tax in taxes}

    updated_articles = []
    for article in articles.items:
        changed = pull_from_pos(
            article=article,
            pos_snapshot=pos_snapshot,
            category=categories_by_name.get(article.category),
            tax=taxes_by_rate.get(article.tax_rate),
        )
        if changed:
            updated_articles.append(article)

    await context.article_repository.update_many(updated_articles)
    return ArticleSynchronizationResult(
        updated=len(updated_articles),
        failed_stores=pos_snapshot.failed_stores,
    )
