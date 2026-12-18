from decimal import Decimal

from tactill import (
    ArticleCreate,
    ArticleUpdate,
    AsyncTactillClient,
    FilterEntity,
    TactillColor,
)
from tactill.exceptions import (
    TactillError,
)

from app.domain.articles.entities.pos import RawArticle
from app.domain.categories.entities import RawCategory
from app.domain.protocols import (
    POSError,
    POSManagerProtocol,
)
from app.domain.taxes.entities import RawTax


class TactillManager(POSManagerProtocol):
    def __init__(self, client: AsyncTactillClient) -> None:
        self.client = client

    async def get_taxes(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawTax]:
        taxes = await self.client.taxes.get_all(limit=limit, skip=skip)
        return [RawTax.model_validate(tax.model_dump()) for tax in taxes]

    async def get_categories(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawCategory]:
        categories = await self.client.categories.get_all(limit=limit, skip=skip)
        return [
            RawCategory.model_validate(category.model_dump()) for category in categories
        ]

    async def get_articles(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawArticle]:
        try:
            articles = await self.client.articles.get_all(
                limit=limit,
                skip=skip,
                # Every article, with or without stock tracking: an article of
                # the app missing from this list was deleted in the POS (Tactill
                # leaves out the deleted ones)
                filters=[FilterEntity(field="is_default", value="false")],
            )
        except TactillError as error:
            raise POSError(str(error)) from error

        return [RawArticle.model_validate(article.model_dump()) for article in articles]

    async def create_article(
        self,
        category_id: str,
        tax_id: str,
        name: str,
        price: Decimal,
    ) -> RawArticle:
        article_create = ArticleCreate(
            category_id=category_id,
            taxes=[tax_id],
            name=name,
            icon_text="    ",
            color=TactillColor.GREEN,
            full_price=price,
        )
        try:
            result = await self.client.articles.create(data=article_create)
        except TactillError as error:
            raise POSError(str(error)) from error

        return RawArticle.model_validate(result.model_dump())

    async def update_article(
        self,
        article_id: str,
        category_id: str,
        tax_id: str,
        name: str,
        price: Decimal,
    ) -> RawArticle:
        article_update = ArticleUpdate(
            category_id=category_id,
            taxes=[tax_id],
            name=name,
            color=TactillColor.GREEN,
            full_price=price,
        )
        try:
            await self.client.articles.update(
                article_id=article_id,
                data=article_update,
            )
            result = await self.client.articles.get(article_id=article_id)
        except TactillError as error:
            raise POSError(str(error)) from error

        return RawArticle.model_validate(result.model_dump())

    async def delete_article(self, article_id: str) -> None:
        try:
            await self.client.articles.delete(article_id=article_id)
        except TactillError as error:
            raise POSError(str(error)) from error
