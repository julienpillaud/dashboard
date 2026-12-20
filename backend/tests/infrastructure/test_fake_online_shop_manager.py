from collections.abc import AsyncIterator

import pytest
from cleanstack.mongo import MongoDocument
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.settings import Settings
from app.domain.articles.entities.online import RawOnlineArticle
from app.domain.protocols import OnlineShopError
from app.infrastructure.fake_online_shop.manager import FakeOnlineShopManager

pytestmark = pytest.mark.anyio

DATABASE = "fake_online_shop_test"
STOCK = 3


@pytest.fixture
async def fake_online_shop_database(
    settings: Settings,
) -> AsyncIterator[AsyncDatabase[MongoDocument]]:
    client: AsyncMongoClient[MongoDocument] = AsyncMongoClient(
        host=str(settings.mongo_uri)
    )
    yield client[DATABASE]
    await client.drop_database(DATABASE)
    await client.close()


@pytest.fixture
def manager(
    fake_online_shop_database: AsyncDatabase[MongoDocument],
) -> FakeOnlineShopManager:
    return FakeOnlineShopManager(database=fake_online_shop_database)


async def add_article(
    database: AsyncDatabase[MongoDocument],
    status: str,
    stock: int,
) -> RawOnlineArticle:
    article = RawOnlineArticle(
        id="1",
        sku="sku-1",
        label="Whisky X",
        stock=stock,
        status=status,
    )
    document = article.model_dump()
    await database["articles"].insert_one(document=document)
    return article


async def test_articles_are_read_back(
    manager: FakeOnlineShopManager,
    fake_online_shop_database: AsyncDatabase[MongoDocument],
) -> None:
    article = await add_article(
        database=fake_online_shop_database,
        status="hidden",
        stock=STOCK,
    )

    articles = await manager.get_articles()

    assert articles == [article]


@pytest.mark.parametrize(
    ("status", "stock", "new_stock", "expected_status"),
    [
        ("visible", 3, 0, "unavailable"),
        ("unavailable", 0, 2, "visible"),
        ("visible", 3, 5, "visible"),
        ("hidden", 3, 0, "hidden"),
        ("hidden", 0, 2, "hidden"),
    ],
)
async def test_update_stock_changes_the_status_like_the_online_shop(
    manager: FakeOnlineShopManager,
    fake_online_shop_database: AsyncDatabase[MongoDocument],
    status: str,
    stock: int,
    new_stock: int,
    expected_status: str,
) -> None:
    article = await add_article(
        database=fake_online_shop_database,
        status=status,
        stock=stock,
    )

    await manager.update_stock(sku=article.sku, stock=new_stock)

    articles = await manager.get_articles()
    assert articles[0].stock == new_stock
    assert articles[0].status == expected_status


async def test_update_stock_of_unknown_article_fails(
    manager: FakeOnlineShopManager,
) -> None:
    with pytest.raises(OnlineShopError):
        await manager.update_stock(sku="unknown", stock=STOCK)
