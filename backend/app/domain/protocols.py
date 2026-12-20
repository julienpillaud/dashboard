from collections.abc import AsyncIterator
from decimal import Decimal
from typing import Protocol

from app.domain.articles.entities.online import RawOnlineArticle
from app.domain.articles.entities.pos import RawArticle
from app.domain.categories.entities import RawCategory
from app.domain.taxes.entities import RawTax


class POSError(Exception):
    pass


class POSRejectedError(POSError):
    pass


class POSUnavailableError(POSError):
    pass


class POSUnexpectedResponseError(POSError):
    pass


class POSManagerProtocol(Protocol):
    async def get_taxes(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawTax]: ...

    async def get_categories(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawCategory]: ...

    async def get_articles(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawArticle]: ...

    async def create_article(
        self,
        category_id: str,
        tax_id: str,
        name: str,
        price: Decimal,
    ) -> RawArticle: ...

    async def update_article(
        self,
        article_id: str,
        category_id: str,
        tax_id: str,
        name: str,
        price: Decimal,
    ) -> RawArticle: ...

    async def delete_article(self, article_id: str) -> None: ...


class OnlineShopError(Exception):
    pass


class OnlineShopRejectedError(OnlineShopError):
    pass


class OnlineShopUnavailableError(OnlineShopError):
    pass


class OnlineShopUnexpectedResponseError(OnlineShopError):
    pass


class OnlineShopManagerProtocol(Protocol):
    async def get_articles(self) -> list[RawOnlineArticle]: ...

    async def update_stock(self, sku: str, stock: int) -> None: ...


class PDFConverterProtocol(Protocol):
    def stream_pdf(
        self,
        html: str,
        /,
        timeout: float = 60,
        chunk_size: int = 65536,
    ) -> AsyncIterator[bytes]: ...
