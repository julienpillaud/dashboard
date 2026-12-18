from collections.abc import AsyncIterator
from decimal import Decimal

import pytest
from cleanstack.mongo import MongoDocument
from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.settings import Settings
from app.domain.protocols import POSError
from app.domain.taxes.entities import RawTax
from app.infrastructure.fake_pos.manager import FakePOSManager
from tests.factories.taxes import generate_raw_tax

pytestmark = pytest.mark.anyio

DATABASE = "fake_pos_test"
PRICE = Decimal("30.00")
NEW_PRICE = Decimal("32.50")


@pytest.fixture
async def fake_pos_database(
    settings: Settings,
) -> AsyncIterator[AsyncDatabase[MongoDocument]]:
    client: AsyncMongoClient[MongoDocument] = AsyncMongoClient(
        host=str(settings.mongo_uri)
    )
    yield client[DATABASE]
    await client.drop_database(DATABASE)
    await client.close()


@pytest.fixture
def manager(fake_pos_database: AsyncDatabase[MongoDocument]) -> FakePOSManager:
    return FakePOSManager(database=fake_pos_database)


async def create_article(manager: FakePOSManager, name: str = "Whisky X") -> str:
    article = await manager.create_article(
        category_id="category-1",
        tax_id="tax-1",
        name=name,
        price=PRICE,
    )
    return article.id


async def test_created_article_is_read_back(manager: FakePOSManager) -> None:
    article_id = await create_article(manager)

    articles = await manager.get_articles()

    assert [article.id for article in articles] == [article_id]
    assert articles[0].name == "Whisky X"
    assert articles[0].full_price == float(PRICE)
    assert articles[0].category_id == "category-1"
    assert articles[0].taxes == ["tax-1"]


async def test_updated_article_is_read_back(manager: FakePOSManager) -> None:
    article_id = await create_article(manager)
    created = (await manager.get_articles())[0]

    updated = await manager.update_article(
        article_id=article_id,
        category_id="category-2",
        tax_id="tax-2",
        name="Whisky Y",
        price=NEW_PRICE,
    )

    assert updated.name == "Whisky Y"
    assert updated.full_price == float(NEW_PRICE)
    assert updated.category_id == "category-2"
    assert updated.taxes == ["tax-2"]
    assert updated.updated_at > created.updated_at
    assert await manager.get_articles() == [updated]


async def test_update_unknown_article_fails(manager: FakePOSManager) -> None:
    with pytest.raises(POSError):
        await manager.update_article(
            article_id="unknown",
            category_id="category-1",
            tax_id="tax-1",
            name="Whisky X",
            price=Decimal("30.00"),
        )


async def test_deleted_article_is_no_longer_read(manager: FakePOSManager) -> None:
    article_id = await create_article(manager)

    await manager.delete_article(article_id=article_id)

    assert await manager.get_articles() == []


async def test_delete_unknown_article_fails(manager: FakePOSManager) -> None:
    with pytest.raises(POSError):
        await manager.delete_article(article_id="unknown")


async def test_get_articles_leaves_out_deleted_articles(
    manager: FakePOSManager,
    fake_pos_database: AsyncDatabase[MongoDocument],
) -> None:
    article_id = await create_article(manager)
    await fake_pos_database["articles"].update_one(
        {"id": article_id}, {"$set": {"deprecated": True}}
    )

    assert await manager.get_articles() == []


@pytest.mark.parametrize(
    "changes",
    [
        {"in_stock": False},
        {"full_price": None},
        {"stock_quantity": None},
    ],
)
async def test_get_articles_keeps_articles_without_stock_tracking(
    manager: FakePOSManager,
    fake_pos_database: AsyncDatabase[MongoDocument],
    changes: dict[str, object],
) -> None:
    article_id = await create_article(manager)
    await fake_pos_database["articles"].update_one(
        {"id": article_id}, {"$set": changes}
    )

    articles = await manager.get_articles()

    assert [article.id for article in articles] == [article_id]


async def test_get_taxes_returns_active_taxes(
    manager: FakePOSManager,
    fake_pos_database: AsyncDatabase[MongoDocument],
) -> None:
    tax = generate_raw_tax(rate=20.0)
    deprecated_tax = generate_raw_tax(rate=5.5, deprecated=True)
    await fake_pos_database["taxes"].insert_many(
        [tax.model_dump(), deprecated_tax.model_dump()]
    )

    taxes: list[RawTax] = await manager.get_taxes()

    assert taxes == [tax]
