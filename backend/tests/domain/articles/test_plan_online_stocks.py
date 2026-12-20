from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.online import (
    OnlineArticle,
    OnlineStock,
    RawOnlineArticle,
)
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.online import get_online_sku, plan_online_stocks
from app.domain.stores.entities import Store
from tests.factories.articles import generate_article
from tests.factories.categories import generate_category
from tests.factories.stores import generate_store
from tests.factories.taxes import generate_tax

POS_STOCK = 5


def build_article(store: Store) -> Article:
    # Linked to the online shop of the store, with POS_STOCK in the POS
    article = generate_article(
        stores=[store],
        tax=generate_tax(stores=[store]),
        category=generate_category(stores=[store]),
        stock_quantity=POS_STOCK,
    )
    store_article = article.store_mapping[str(store.id)]
    store_article.online_shop = OnlineArticle(status=SyncStatus.SYNCED)
    return article


def build_raw(article: Article, stock: int) -> RawOnlineArticle:
    return RawOnlineArticle(
        id="1",
        sku=get_online_sku(article),
        label=article.name,
        stock=stock,
        status="visible",
    )


def test_sends_the_pos_stock_when_it_differs() -> None:
    store = generate_store()
    article = build_article(store)

    stocks = plan_online_stocks(
        store=store,
        articles=[article],
        raws=[build_raw(article, stock=2)],
    )

    assert stocks == [
        OnlineStock(
            sku=get_online_sku(article),
            stock=POS_STOCK,
            name=article.name,
            previous_stock=2,
        )
    ]


def test_sends_nothing_when_the_stock_is_the_same() -> None:
    store = generate_store()
    article = build_article(store)

    stocks = plan_online_stocks(
        store=store,
        articles=[article],
        raws=[build_raw(article, stock=POS_STOCK)],
    )

    assert stocks == []


def test_skips_an_article_missing_from_the_online_shop() -> None:
    store = generate_store()
    article = build_article(store)

    stocks = plan_online_stocks(store=store, articles=[article], raws=[])

    assert stocks == []


def test_skips_an_article_not_linked_to_the_online_shop() -> None:
    store = generate_store()
    article = build_article(store)
    article.store_mapping[str(store.id)].online_shop = None

    stocks = plan_online_stocks(
        store=store,
        articles=[article],
        raws=[build_raw(article, stock=2)],
    )

    assert stocks == []


def test_skips_an_article_without_stock_in_the_pos() -> None:
    store = generate_store()
    article = build_article(store)
    pos_raw = article.store_mapping[str(store.id)].pos.raw
    assert pos_raw is not None
    pos_raw.stock_quantity = None

    stocks = plan_online_stocks(
        store=store,
        articles=[article],
        raws=[build_raw(article, stock=2)],
    )

    assert stocks == []
