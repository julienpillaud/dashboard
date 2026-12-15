import asyncio
from decimal import Decimal

from app.domain.articles.entities import (
    Article,
    PosAction,
    POSAPIResult,
    POSResultStatus,
    PosTask,
    RawArticle,
)
from app.domain.articles.references import ArticleReferences, StorePrice
from app.domain.categories.entities import Category
from app.domain.context import ContextProtocol
from app.domain.exceptions import UnprocessableContentError
from app.domain.logger import logger
from app.domain.protocols import POSError
from app.domain.stores.entities import Store
from app.domain.taxes.entities import Tax


async def create_pos_article(
    context: ContextProtocol,
    /,
    store: Store,
    category: Category,
    tax: Tax,
    name: str,
    price: Decimal,
) -> POSAPIResult[RawArticle]:
    manager = await context.get_pos_manager(store)
    category_id = category.store_mapping[str(store.id)].id
    tax_id = tax.store_mapping[str(store.id)].id

    try:
        raw_article = await manager.create_article(
            category_id=category_id,
            tax_id=tax_id,
            name=name,
            price=price,
        )
    except POSError as error:
        logger.warning(f"Failed to create article in store {store.name}: {error}")
        return POSAPIResult(status=POSResultStatus.FAILED, data=None)

    return POSAPIResult(status=POSResultStatus.SUCCESS, data=raw_article)


async def update_pos_article(
    context: ContextProtocol,
    /,
    article_id: str,
    store: Store,
    category: Category,
    tax: Tax,
    name: str,
    price: Decimal,
) -> POSAPIResult[RawArticle]:
    manager = await context.get_pos_manager(store)
    category_id = category.store_mapping[str(store.id)].id
    tax_id = tax.store_mapping[str(store.id)].id

    try:
        raw_article = await manager.update_article(
            article_id=article_id,
            category_id=category_id,
            tax_id=tax_id,
            name=name,
            price=price,
        )
    except POSError as error:
        logger.warning(f"Failed to update article in store {store.name}: {error}")
        return POSAPIResult(status=POSResultStatus.FAILED, data=None)

    return POSAPIResult(status=POSResultStatus.SUCCESS, data=raw_article)


async def fetch_pos_articles(
    context: ContextProtocol,
    /,
    store: Store,
) -> list[RawArticle] | None:
    manager = await context.get_pos_manager(store)
    try:
        return await manager.get_articles(limit=3000)
    except POSError as error:
        logger.warning(f"Failed to fetch articles for store {store.name}: {error}")
        return None


def plan_pos_tasks(
    article: Article,
    store_prices: list[StorePrice],
    has_pos_changes: bool,
) -> list[PosTask]:
    """Decide what to do in the POS of each store so that it matches the app.

    store_prices: the price wanted in each store (new ones, or the current ones)
    has_pos_changes: True if a field sent to the POS changed in the app
    Stores with nothing to do are left out.
    """
    tasks = []
    for store, price in store_prices:
        pos_article = article.store_mapping.get(str(store.id))
        # Never sent to the POS of this store (new article, or store added after it)
        if pos_article is None:
            action = PosAction.CREATE
        else:
            action = pos_article.required_action(
                price=price,
                has_pos_changes=has_pos_changes,
            )

        if action != PosAction.NONE:
            tasks.append(PosTask(store=store, action=action, price=price))

    return tasks


def check_pos_references(tasks: list[PosTask], references: ArticleReferences) -> None:
    """Check that the category and the tax exist in the POS of each store to call.

    The POS needs their ids to create or update the article: without them,
    the call cannot be made. Only the stores with a task are checked.
    """
    missing = []
    for task in tasks:
        store_id = str(task.store.id)
        if store_id not in references.category.store_mapping:
            missing.append(f"category {references.category.name} ({task.store.name})")
        if store_id not in references.tax.store_mapping:
            missing.append(f"tax {references.tax.rate} ({task.store.name})")

    if missing:
        raise UnprocessableContentError(f"Not found in the POS: {', '.join(missing)}")


async def run_pos_action(
    context: ContextProtocol,
    /,
    article: Article,
    references: ArticleReferences,
    task: PosTask,
) -> POSAPIResult[RawArticle]:
    """Do one task in the POS of its store, with the values of the article."""
    match task.action:
        # Not in the POS yet: create it
        case PosAction.CREATE:
            return await create_pos_article(
                context,
                store=task.store,
                category=references.category,
                tax=references.tax,
                name=article.name,
                price=task.price,
            )

        # Already in the POS: update it, found by its POS id
        case PosAction.UPDATE:
            raw = article.store_mapping[str(task.store.id)].raw
            assert raw is not None, "an article to update always has a POS id"

            return await update_pos_article(
                context,
                article_id=raw.id,
                store=task.store,
                category=references.category,
                tax=references.tax,
                name=article.name,
                price=task.price,
            )

        # Never planned (plan_pos_tasks leaves these stores out)
        case PosAction.NONE:
            raise ValueError("Nothing to do in the POS")


async def push_to_pos(
    context: ContextProtocol,
    /,
    article: Article,
    references: ArticleReferences,
    store_prices: list[StorePrice],
    has_pos_changes: bool,
) -> None:
    """Make the POS of each store match the article, then store the results in it.

    store_prices: the price wanted in each store (new ones, or the current ones)
    has_pos_changes: True if a field sent to the POS changed in the app
    The article is changed, not saved.
    """
    # 1. Decide what to do in each store, and check it can be done
    tasks = plan_pos_tasks(
        article=article,
        store_prices=store_prices,
        has_pos_changes=has_pos_changes,
    )
    check_pos_references(tasks=tasks, references=references)

    # 2. Do it in every store at once
    results = await asyncio.gather(
        *(
            run_pos_action(context, article=article, references=references, task=task)
            for task in tasks
        )
    )

    # 3. Store the results in the article
    for task, result in zip(tasks, results, strict=True):
        article.apply_pos_result(task=task, result=result)
