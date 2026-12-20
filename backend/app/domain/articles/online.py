from app.domain.articles.entities.articles import Article, ArticleStatus
from app.domain.articles.entities.online import OnlineStock, RawOnlineArticle
from app.domain.context import ContextProtocol
from app.domain.logger import logger
from app.domain.protocols import OnlineShopError
from app.domain.stores.entities import Store


def get_online_sku(article: Article) -> str:
    # The online shop knows the article by its id, without dashes
    return article.id.hex


def get_article_status(raw: RawOnlineArticle) -> ArticleStatus:
    match raw.status:
        # Shown in the online shop, buyable or not (no stock)
        case "visible" | "unavailable":
            return ArticleStatus.VISIBLE

        # Hidden, or any other state of the online shop (draft...)
        case _:
            return ArticleStatus.HIDDEN


def plan_online_stocks(
    store: Store,
    articles: list[Article],
    raws: list[RawOnlineArticle],
) -> list[OnlineStock]:
    """The stocks of the POS of the store that the online shop does not have yet.

    Only for the articles linked to the online shop of the store, found in it,
    with a stock known in the POS.
    """
    raws_by_sku = {}
    for raw in raws:
        raws_by_sku[raw.sku] = raw

    stocks = []
    for article in articles:
        store_article = article.store_mapping.get(str(store.id))
        if store_article is None or store_article.online_shop is None:
            continue

        pos_raw = store_article.pos.raw
        if pos_raw is None or pos_raw.stock_quantity is None:
            continue

        sku = get_online_sku(article)
        online_raw = raws_by_sku.get(sku)
        if online_raw is None or online_raw.stock == pos_raw.stock_quantity:
            continue

        stocks.append(
            OnlineStock(
                sku=sku,
                stock=pos_raw.stock_quantity,
                name=article.name,
                previous_stock=online_raw.stock,
            )
        )

    return stocks


async def push_online_stocks(
    context: ContextProtocol,
    /,
    store: Store,
    articles: list[Article],
) -> None:
    """Send to the online shop of the store the stocks read in its POS.

    A failure is only logged: the next synchronization sends what is missing.
    """
    try:
        manager = await context.get_online_shop_manager(store=store)
        raws = await manager.get_articles()
    except OnlineShopError as error:
        logger.warning(f"Failed to read the online shop of store {store.name}: {error}")
        return

    stocks = plan_online_stocks(store=store, articles=articles, raws=raws)
    logger.info(
        f"Online shop of store {store.name}: {len(raws)} products read,"
        f" {len(stocks)} stocks to send"
    )

    sent = 0
    for stock in stocks:
        try:
            await manager.update_stock(sku=stock.sku, stock=stock.stock)
        except OnlineShopError as error:
            logger.warning(
                f"Failed to update the stock of {stock.name} ({stock.sku})"
                f" in the online shop of store {store.name}: {error}"
            )
            continue

        sent += 1
        logger.info(
            f"{stock.name} ({stock.sku}) in the online shop of store {store.name}:"
            f" stock {stock.previous_stock} -> {stock.stock}"
        )

    logger.info(f"Online shop of store {store.name}: {sent} stocks sent")
