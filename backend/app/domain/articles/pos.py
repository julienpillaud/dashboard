import asyncio
import uuid
from decimal import Decimal

from app.domain.articles.entities.articles import MAX_ARTICLES, Article
from app.domain.articles.entities.pos import (
    PosAction,
    POSAPIResult,
    PosDifference,
    PosField,
    POSResultStatus,
    PosSnapshot,
    PosTask,
    PosValues,
    RawArticle,
)
from app.domain.articles.references import ArticleReferences, References, StorePrice
from app.domain.categories.entities import Category
from app.domain.context import ContextProtocol
from app.domain.exceptions import UnprocessableContentError
from app.domain.logger import logger
from app.domain.orphans.entities import OrphanArticle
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
    category_id = category.store_mapping[str(store.id)].id
    tax_id = tax.store_mapping[str(store.id)].id

    try:
        manager = await context.get_pos_manager(store=store)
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
    category_id = category.store_mapping[str(store.id)].id
    tax_id = tax.store_mapping[str(store.id)].id

    try:
        manager = await context.get_pos_manager(store=store)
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
    try:
        manager = await context.get_pos_manager(store=store)
        raws = await manager.get_articles(limit=MAX_ARTICLES)
    except POSError as error:
        logger.warning(f"Failed to fetch articles for store {store.name}: {error}")
        return None

    logger.info(f"POS of store {store.name}: {len(raws)} articles read")
    return raws


async def fetch_pos_snapshot(
    context: ContextProtocol,
    /,
    stores: list[Store],
) -> PosSnapshot:
    """Read the articles of the POS of every store at once."""
    results = await asyncio.gather(
        *(fetch_pos_articles(context, store=store) for store in stores)
    )

    raws_by_store = {}
    for store, raws in zip(stores, results, strict=True):
        if raws is not None:
            raws_by_store[str(store.id)] = {raw.id: raw for raw in raws}

    return PosSnapshot(raws_by_store=raws_by_store)


def get_expected_pos_values(
    article: Article,
    store_id: str,
    category: Category | None,
    tax: Tax | None,
) -> PosValues | None:
    """What the POS of a store should have for the article, from the app.

    None if the category or the tax is unknown, or has no Tactill id in this
    store: there is nothing to compare with.
    """
    pos_article = article.store_mapping[store_id].pos
    pos_category = category.store_mapping.get(store_id) if category else None
    pos_tax = tax.store_mapping.get(store_id) if tax else None
    if pos_category is None or pos_tax is None:
        logger.warning(
            f"Cannot check {article.name} in store {store_id}:"
            " category or tax unknown in this POS"
        )
        return None

    return PosValues(
        name=article.name,
        price=pos_article.price,
        category_id=pos_category.id,
        tax_id=pos_tax.id,
    )


def find_tax_rates(
    references: References,
    store_id: str,
    pos_ids: list[str],
) -> str | None:
    """The rates of the taxes that have these Tactill ids in a store.

    None if there is none, or if one of them is unknown to the app.
    """
    if not pos_ids:
        return None

    rates = []
    for pos_id in pos_ids:
        tax = references.get_pos_tax(store_id=store_id, pos_id=pos_id)
        if tax is None:
            return None
        rates.append(str(tax.rate))

    return ", ".join(rates)


def describe_pos_differences(
    article: Article,
    store: Store,
    references: References,
) -> list[PosDifference]:
    """The fields that differ between the app and the POS of a store, readable.

    The POS knows the category and the tax by their Tactill ids: they are
    shown by their name and rate in the app.
    """
    store_id = str(store.id)
    pos_article = article.store_mapping[store_id].pos
    raw = pos_article.raw
    assert raw is not None, "an article with differences always has a raw"

    expected = get_expected_pos_values(
        article=article,
        store_id=store_id,
        category=references.get_category(article.category),
        tax=references.get_tax(article.tax_rate),
    )
    # Category or tax unknown in this POS: nothing to compare with
    if expected is None:
        return []

    pos_category = references.get_pos_category(
        store_id=store_id,
        pos_id=raw.category_id,
    )
    app_values = {
        PosField.NAME: article.name,
        PosField.PRICE: str(pos_article.price),
        PosField.CATEGORY: article.category,
        PosField.TAX: str(article.tax_rate),
    }
    pos_values = {
        PosField.NAME: raw.name,
        PosField.PRICE: None if raw.full_price is None else str(raw.full_price),
        PosField.CATEGORY: None if pos_category is None else pos_category.name,
        PosField.TAX: find_tax_rates(
            references=references,
            store_id=store_id,
            pos_ids=raw.taxes,
        ),
    }

    differences = []
    for field in expected.differences(raw):
        differences.append(
            PosDifference(field=field, app=app_values[field], pos=pos_values[field])
        )

    return differences


def pull_from_pos(
    article: Article,
    pos_snapshot: PosSnapshot,
    references: References,
) -> bool:
    """Store in the article the raws read from the POS of each store.

    Each raw is compared with the app: a change made by hand in the POS is a drift,
    an article missing from the POS was deleted there by hand.
    Returns True if the article changed (it must be saved). The article is not saved.
    """
    category = references.get_category(article.category)
    tax = references.get_tax(article.tax_rate)
    changed = False
    for store_id, store_article in article.store_mapping.items():
        pos_article = store_article.pos
        store_name = references.get_store_name(store_id)
        # Not in this POS (creation failed, or already deleted): nothing to look for
        if pos_article.raw is None:
            continue

        # The POS did not answer: nothing is known, left as it is
        if not pos_snapshot.has_answered(store_id):
            continue

        raw = pos_snapshot.find(store_id=store_id, pos_id=pos_article.raw.id)
        if raw is None:
            pos_article.apply_pos_deletion()
            logger.info(f"{article.name} in store {store_name}: deleted in the POS")
            changed = True
            continue

        expected = get_expected_pos_values(
            article=article,
            store_id=store_id,
            category=category,
            tax=tax,
        )
        # Even when the raw did not change: a drift may already be in it
        # (changes made in the POS before drifts were detected)
        old_stock = pos_article.raw.stock_quantity
        old_status = pos_article.status
        if pos_article.apply_pos_raw(raw=raw, expected=expected):
            changed = True

        if raw.stock_quantity != old_stock:
            logger.info(
                f"{article.name} in store {store_name}:"
                f" stock {old_stock} -> {raw.stock_quantity}"
            )
        if pos_article.status != old_status:
            logger.info(
                f"{article.name} in store {store_name}:"
                f" status {old_status} -> {pos_article.status}"
            )

    return changed


def find_orphans(
    store: Store,
    articles: list[Article],
    references: References,
    pos_snapshot: PosSnapshot,
    current_orphans: list[OrphanArticle],
) -> list[OrphanArticle]:
    store_id = str(store.id)
    linked_ids = set()
    for article in articles:
        store_article = article.store_mapping.get(store_id)
        if store_article is not None and store_article.pos.raw is not None:
            linked_ids.add(store_article.pos.raw.id)

    # Already listed: keeps its id, so a panel opened on it stays valid
    current_ids = {}
    for orphan in current_orphans:
        current_ids[orphan.pos_id] = orphan.id

    orphans = []
    for raw in pos_snapshot.raws_by_store[store_id].values():
        if raw.id in linked_ids:
            continue

        category = references.get_pos_category(
            store_id=store_id,
            pos_id=raw.category_id,
        )
        if category is None:
            continue

        orphan_id = current_ids[raw.id] if raw.id in current_ids else uuid.uuid7()

        orphans.append(
            OrphanArticle(
                id=orphan_id,
                store_id=store.id,
                store_name=store.name,
                pos_id=raw.id,
                name=raw.name,
                category=category.name,
                price=None if raw.full_price is None else Decimal(str(raw.full_price)),
                stock_quantity=raw.stock_quantity,
                barcode=raw.barcode,
                created_at=raw.created_at,
            )
        )

    return orphans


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
        store_article = article.store_mapping.get(str(store.id))
        # Never sent to the POS of this store: new article
        if store_article is None:
            action = PosAction.CREATE
        else:
            action = store_article.pos.required_action(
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
            raw = article.store_mapping[str(task.store.id)].pos.raw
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
    # Decide what to do in each store, and check it can be done
    tasks = plan_pos_tasks(
        article=article,
        store_prices=store_prices,
        has_pos_changes=has_pos_changes,
    )
    check_pos_references(tasks=tasks, references=references)

    # Do it in every store at once
    results = await asyncio.gather(
        *(
            run_pos_action(context, article=article, references=references, task=task)
            for task in tasks
        )
    )

    # Store the results in the article
    for task, result in zip(tasks, results, strict=True):
        article.apply_pos_result(task=task, result=result)
