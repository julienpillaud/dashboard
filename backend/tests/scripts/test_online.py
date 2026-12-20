import pytest

from app.domain.articles.entities.articles import Article, ArticleStatus
from app.domain.articles.entities.online import RawOnlineArticle
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.online import get_online_sku
from app.domain.stores.entities import Store
from scripts.online import link_online_article
from tests.factories.articles import generate_article
from tests.factories.categories import generate_category
from tests.factories.stores import generate_store
from tests.factories.taxes import generate_tax


def build_article(store: Store, status: ArticleStatus) -> Article:
    stores = [store]
    tax = generate_tax(stores=stores)
    category = generate_category(stores=stores)
    return generate_article(
        stores=stores,
        tax=tax,
        category=category,
        article_status=status,
    )


def build_raw(article: Article, status: str) -> RawOnlineArticle:
    sku = get_online_sku(article=article)
    return RawOnlineArticle(id="1", sku=sku, label=article.name, stock=3, status=status)


@pytest.mark.parametrize(
    ("online_status", "current_status", "expected_status"),
    [
        ("hidden", ArticleStatus.VISIBLE, ArticleStatus.HIDDEN),
        ("visible", ArticleStatus.HIDDEN, ArticleStatus.VISIBLE),
        ("unavailable", ArticleStatus.HIDDEN, ArticleStatus.VISIBLE),
    ],
)
def test_found_article_is_linked_with_the_status_of_the_online_shop(
    online_status: str,
    current_status: ArticleStatus,
    expected_status: ArticleStatus,
) -> None:
    store = generate_store()
    # Starts with the other status: it must be replaced
    article = build_article(store=store, status=current_status)
    raw = build_raw(article=article, status=online_status)

    link_online_article(
        article=article,
        store_id=str(store.id),
        raws_by_sku={raw.sku: raw},
    )

    online_article = article.store_mapping[str(store.id)].online_shop
    assert online_article is not None
    assert online_article.status == SyncStatus.SYNCED
    assert online_article.raw == raw
    assert article.status == expected_status


def test_missing_article_is_to_be_created() -> None:
    store = generate_store()
    article = build_article(store=store, status=ArticleStatus.VISIBLE)

    link_online_article(article=article, store_id=str(store.id), raws_by_sku={})

    online_article = article.store_mapping[str(store.id)].online_shop
    assert online_article is not None
    assert online_article.status == SyncStatus.NOT_CREATED
    assert online_article.raw is None
    # Nothing known from the online shop: left as it is
    assert article.status == ArticleStatus.VISIBLE
