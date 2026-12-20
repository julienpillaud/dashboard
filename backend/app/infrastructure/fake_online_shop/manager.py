from cleanstack.mongo import MongoDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.domain.articles.entities.online import RawOnlineArticle
from app.domain.protocols import OnlineShopError, OnlineShopManagerProtocol

FAKE_ONLINE_SHOP_DATABASE_PREFIX = "fake_online_shop_"


def get_fake_online_shop_database_name(store_slug: str) -> str:
    return f"{FAKE_ONLINE_SHOP_DATABASE_PREFIX}{store_slug}"


def get_status_after_stock(status: str, stock: int) -> str:
    match status:
        # Like Wizishop: a shown article becomes unavailable without stock
        case "visible" if stock <= 0:
            return "unavailable"

        # Like Wizishop: an unavailable article is shown again with stock
        case "unavailable" if stock > 0:
            return "visible"

        # Hidden, or no change: left as it is
        case _:
            return status


class FakeOnlineShopManager(OnlineShopManagerProtocol):
    def __init__(self, database: AsyncDatabase[MongoDocument]) -> None:
        # The database of the fake online shop of one store
        self.database = database

    async def get_articles(self) -> list[RawOnlineArticle]:
        cursor = self.database["articles"].find(filter={}, projection={"_id": False})
        documents = await cursor.to_list()

        articles = []
        for document in documents:
            article = RawOnlineArticle.model_validate(document)
            articles.append(article)
        return articles

    async def update_stock(self, sku: str, stock: int) -> None:
        document = await self.database["articles"].find_one(filter={"sku": sku})
        if document is None:
            raise OnlineShopError(f"Article {sku} not found")

        status = get_status_after_stock(status=document["status"], stock=stock)
        await self.database["articles"].update_one(
            filter={"sku": sku},
            update={"$set": {"stock": stock, "status": status}},
        )
