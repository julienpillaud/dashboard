from decimal import Decimal

import pytest

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.pos import push_to_pos
from app.domain.articles.references import ArticleReferences, StorePrice
from app.domain.context import ContextProtocol
from app.domain.exceptions import UnprocessableContentError
from app.domain.stores.entities import Store
from tests.factories.articles import generate_article
from tests.factories.categories import generate_category
from tests.factories.stores import generate_store
from tests.factories.taxes import generate_tax
from tests.mocks.pos_manager import FakePOSManager

pytestmark = pytest.mark.anyio

PRICE = Decimal("30.00")


def build(stores: list[Store]) -> tuple[Article, ArticleReferences]:
    # Synced in every store, at PRICE
    category = generate_category(stores=stores)
    tax = generate_tax(stores=stores)
    article = generate_article(stores=stores, tax=tax, category=category, price=PRICE)
    return article, ArticleReferences(category=category, tax=tax, stores=stores)


def same_prices(stores: list[Store]) -> list[StorePrice]:
    return [StorePrice(store=store, price=PRICE) for store in stores]


def statuses(article: Article, stores: list[Store]) -> list[SyncStatus]:
    return [article.store_mapping[str(store.id)].pos.status for store in stores]


async def test_fixes_every_store(
    context: ContextProtocol,
    pos_manager: FakePOSManager,
) -> None:
    stores = [generate_store() for _ in range(3)]
    article, references = build(stores)
    out_of_sync_raw = article.store_mapping[str(stores[1].id)].pos.raw
    assert out_of_sync_raw is not None
    pos_manager.add_articles([out_of_sync_raw])
    article.store_mapping[str(stores[0].id)].pos.status = SyncStatus.NOT_CREATED
    article.store_mapping[str(stores[0].id)].pos.raw = None
    article.store_mapping[str(stores[1].id)].pos.status = SyncStatus.OUT_OF_SYNC

    await push_to_pos(
        context,
        article=article,
        references=references,
        store_prices=same_prices(stores),
        has_pos_changes=False,
    )

    assert statuses(article, stores) == [SyncStatus.SYNCED] * len(stores)
    # Created in the first store, updated in the second, nothing in the third
    assert pos_manager.update_calls == [out_of_sync_raw.id]
    assert len(pos_manager.articles) == len(stores) - 1


async def test_nothing_to_do(
    context: ContextProtocol,
    pos_manager: FakePOSManager,
) -> None:
    stores = [generate_store() for _ in range(3)]
    article, references = build(stores)

    await push_to_pos(
        context,
        article=article,
        references=references,
        store_prices=same_prices(stores),
        has_pos_changes=False,
    )

    assert statuses(article, stores) == [SyncStatus.SYNCED] * len(stores)
    assert pos_manager.update_calls == []
    assert pos_manager.articles == []


async def test_missing_pos_reference_calls_nothing(
    context: ContextProtocol,
    pos_manager: FakePOSManager,
) -> None:
    stores = [generate_store() for _ in range(3)]
    article, references = build(stores)
    references = references._replace(category=generate_category(stores=stores[:2]))

    with pytest.raises(UnprocessableContentError):
        await push_to_pos(
            context,
            article=article,
            references=references,
            store_prices=same_prices(stores),
            has_pos_changes=True,
        )

    assert pos_manager.update_calls == []
