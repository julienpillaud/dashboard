from wizishop import AsyncWiziShopClient
from wizishop.exceptions import (
    WiziShopError,
    WiziShopRejectedError,
    WiziShopUnavailableError,
    WiziShopUnexpectedResponseError,
)

from app.domain.articles.entities.online import RawOnlineArticle
from app.domain.protocols import (
    OnlineShopError,
    OnlineShopManagerProtocol,
    OnlineShopRejectedError,
    OnlineShopUnavailableError,
    OnlineShopUnexpectedResponseError,
)

# Most products Wizishop returns in one page
PAGE_LIMIT = 100


def to_online_shop_error(error: WiziShopError) -> OnlineShopError:
    message = str(error)
    match error:
        # Refused by Wizishop (4xx): sending it again changes nothing
        case WiziShopRejectedError():
            return OnlineShopRejectedError(message)

        # Wizishop did not answer, or failed (5xx): may work later
        case WiziShopUnavailableError():
            return OnlineShopUnavailableError(message)

        # Wizishop answered, but not what the package expects
        case WiziShopUnexpectedResponseError():
            return OnlineShopUnexpectedResponseError(message)

        # Any other error of the package
        case _:
            return OnlineShopError(message)


class WizishopManager(OnlineShopManagerProtocol):
    def __init__(self, client: AsyncWiziShopClient) -> None:
        self.client = client

    async def get_articles(self) -> list[RawOnlineArticle]:
        articles = []
        page = 1
        pages = 1
        while page <= pages:
            try:
                response = await self.client.products.get_all(
                    limit=PAGE_LIMIT,
                    page=page,
                )
            except WiziShopError as error:
                raise to_online_shop_error(error) from error

            for product in response.results:
                product_data = product.model_dump(mode="json")
                article = RawOnlineArticle.model_validate(product_data)
                articles.append(article)
            pages = response.pages
            page += 1

        return articles

    async def update_stock(self, sku: str, stock: int) -> None:
        try:
            await self.client.skus.update_stock(sku=sku, stock=stock)
        except WiziShopError as error:
            raise to_online_shop_error(error) from error
