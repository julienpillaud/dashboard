"""Simulated POS stored in MongoDB (development only).

It behaves like TactillManager, but its state lives in a dedicated database
(FAKE_POS_DATABASE) instead of the real POS: what the app writes is stored,
and read back by the synchronization.

Each collection (articles, categories, taxes) holds raw entities, with the id
of the store they belong to (store_id). Edit them directly to simulate a
change made in the POS.
"""

import datetime
from decimal import Decimal
from typing import Any

from bson import ObjectId
from cleanstack.mongo import MongoDocument
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from tactill import TactillColor

from app.domain.articles.entities import RawArticle
from app.domain.categories.entities import RawCategory
from app.domain.protocols import POSError, POSManagerProtocol
from app.domain.taxes.entities import RawTax

FAKE_POS_DATABASE = "fake_pos"


def to_raw_fields(document: MongoDocument) -> dict[str, Any]:
    return {k: v for k, v in document.items() if k not in {"_id", "store_id"}}


class FakePOSManager(POSManagerProtocol):
    def __init__(self, database: AsyncDatabase[MongoDocument], store_id: str) -> None:
        self.database = database
        self.store_id = store_id

    async def _find(
        self,
        collection: str,
        query: dict[str, Any],
        limit: int,
        skip: int,
    ) -> list[MongoDocument]:
        # Same default as Tactill: deleted (deprecated) entities are excluded
        cursor = self.database[collection].find(
            {"store_id": self.store_id, "deprecated": False, **query},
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
        # Same filters as TactillManager.get_articles
        documents = await self._find(
            "articles",
            {
                "in_stock": True,
                "full_price": {"$ne": None},
                "stock_quantity": {"$ne": None},
            },
            limit=limit,
            skip=skip,
        )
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
        await self.database["articles"].insert_one(
            {"store_id": self.store_id, **article.model_dump()}
        )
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
            {"store_id": self.store_id, "id": article_id},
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
