"""Simulated POS stored in MongoDB (development only).

It behaves like TactillManager, but its state lives in MongoDB instead of the
real POS: what the app writes is stored, and read back by the synchronization.

Like the real POS, each store has its own: one database per store, named after
its slug (fake_pos_pessac...). Each one holds raw entities, as Tactill returns
them (articles, categories, taxes). Edit them directly to simulate a change
made in the POS of that store.
"""

import datetime
from decimal import Decimal
from typing import Any

from bson import ObjectId
from cleanstack.mongo import MongoDocument
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from tactill import TactillColor

from app.domain.articles.entities.pos import RawArticle
from app.domain.categories.entities import RawCategory
from app.domain.protocols import POSError, POSManagerProtocol
from app.domain.taxes.entities import RawTax

FAKE_POS_DATABASE_PREFIX = "fake_pos_"


def get_fake_pos_database_name(store_slug: str) -> str:
    return f"{FAKE_POS_DATABASE_PREFIX}{store_slug}"


def to_raw_fields(document: MongoDocument) -> dict[str, Any]:
    return {k: v for k, v in document.items() if k != "_id"}


class FakePOSManager(POSManagerProtocol):
    def __init__(self, database: AsyncDatabase[MongoDocument]) -> None:
        # The database of the fake POS of one store
        self.database = database

    async def _find(
        self,
        collection: str,
        query: dict[str, Any],
        limit: int,
        skip: int,
    ) -> list[MongoDocument]:
        # Same default as Tactill: deleted (deprecated) entities are excluded
        cursor = self.database[collection].find(
            {"deprecated": False, **query},
            skip=skip,
            limit=limit,
        )
        return await cursor.to_list()

    async def get_taxes(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawTax]:
        documents = await self._find("taxes", {}, limit=limit, skip=skip)
        return [RawTax.model_validate(to_raw_fields(d)) for d in documents]

    async def get_categories(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawCategory]:
        documents = await self._find("categories", {}, limit=limit, skip=skip)
        return [RawCategory.model_validate(to_raw_fields(d)) for d in documents]

    async def get_articles(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> list[RawArticle]:
        # Same as TactillManager.get_articles: every article but the deleted ones
        documents = await self._find("articles", {}, limit=limit, skip=skip)
        return [RawArticle.model_validate(to_raw_fields(d)) for d in documents]

    async def create_article(
        self,
        category_id: str,
        tax_id: str,
        name: str,
        price: Decimal,
    ) -> RawArticle:
        current_time = datetime.datetime.now(datetime.UTC)
        article = RawArticle(
            id=str(ObjectId()),
            name=name,
            deprecated=False,
            created_at=current_time,
            updated_at=current_time,
            category_id=category_id,
            taxes=[tax_id],
            icon_text="    ",
            color=TactillColor.GREEN.value,
            barcode=None,
            in_stock=True,
            reference=None,
            full_price=float(price),
            stock_quantity=0,
        )
        await self.database["articles"].insert_one(article.model_dump())
        return article

    async def update_article(
        self,
        article_id: str,
        category_id: str,
        tax_id: str,
        name: str,
        price: Decimal,
    ) -> RawArticle:
        document = await self.database["articles"].find_one_and_update(
            {"id": article_id},
            {
                "$set": {
                    "category_id": category_id,
                    "taxes": [tax_id],
                    "name": name,
                    "color": TactillColor.GREEN.value,
                    "full_price": float(price),
                    "updated_at": datetime.datetime.now(datetime.UTC),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        if document is None:
            raise POSError(f"Article {article_id} not found")

        return RawArticle.model_validate(to_raw_fields(document))

    async def delete_article(self, article_id: str) -> None:
        # Like Tactill: the article is kept, marked as deleted
        result = await self.database["articles"].update_one(
            {"id": article_id},
            {
                "$set": {
                    "deprecated": True,
                    "updated_at": datetime.datetime.now(datetime.UTC),
                }
            },
        )
        if result.matched_count == 0:
            raise POSError(f"Article {article_id} not found")
