from app.domain.articles.entities.online import RawOnlineArticle
from app.domain.protocols import OnlineShopError, OnlineShopManagerProtocol


class FakeOnlineShopManager(OnlineShopManagerProtocol):
    def __init__(self) -> None:
        self.articles: list[RawOnlineArticle] = []
        # True to simulate an online shop that does not answer
        self.unavailable = False

    def reset(self) -> None:
        self.unavailable = False
        self.articles.clear()

    async def get_articles(self) -> list[RawOnlineArticle]:
        if self.unavailable:
            raise OnlineShopError("Online shop unavailable")
        return self.articles

    async def update_stock(self, sku: str, stock: int) -> None:
        if self.unavailable:
            raise OnlineShopError("Online shop unavailable")
        for index, article in enumerate(self.articles):
            if article.sku == sku:
                self.articles[index] = article.model_copy(update={"stock": stock})
                return
        raise OnlineShopError(f"Unknown sku {sku}")
