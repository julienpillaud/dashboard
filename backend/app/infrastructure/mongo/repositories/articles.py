import re
import unicodedata
import uuid
from typing import Any

from cleanstack import (
    EntityId,
    FilterEntity,
    FilterOperator,
    PaginatedResponse,
    Pagination,
    SortEntity,
    SortOrder,
)
from cleanstack.exceptions import InvalidFilterError
from cleanstack.mongo import AsyncMongoRepository, MongoDocument
from cleanstack.mongo.utils import normalize_ids
from pymongo import DeleteOne, ReplaceOne
from pymongo.asynchronous.client_session import AsyncClientSession
from pymongo.asynchronous.database import AsyncDatabase

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.repository import ArticleRepositoryProtocol

ACCENT_VARIANTS = {
    "a": "aàâäáãå",
    "c": "cç",
    "e": "eéèêë",
    "i": "iîïíì",
    "n": "nñ",
    "o": "oôöóòõ",
    "u": "uùûüú",
    "y": "yÿý",
}
ALLOWED_FILTERS = ["store_id", "category", "raw.name", "pos_status"]

# pos_status=anomaly: articles with at least one store that is not synced.
# store_mapping keys are store ids, so the stores are turned into a list first
POS_STATUS_ANOMALY = "anomaly"
POS_STATUS_ANOMALY_EXPRESSION = {
    "$anyElementTrue": {
        "$map": {
            "input": {"$objectToArray": "$store_mapping"},
            "as": "store",
            "in": {"$ne": ["$$store.v.pos.status", SyncStatus.SYNCED.value]},
        }
    }
}


def accent_insensitive_pattern(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text)
    base = "".join(c for c in decomposed if not unicodedata.combining(c))
    parts = []
    for char in base:
        variants = ACCENT_VARIANTS.get(char.lower())
        parts.append(f"[{variants}{variants.upper()}]" if variants else re.escape(char))
    return "".join(parts)


class ArticleMongoAdapter(AsyncMongoRepository[Article]):
    def search_stage(self, search: str | None) -> list[MongoDocument]:
        if not search or not search.strip():
            return []

        pattern = accent_insensitive_pattern(search.strip())
        conditions = [
            {field: {"$regex": pattern, "$options": "i"}}
            for field in self.searchable_fields
        ]
        return [{"$match": {"$or": conditions}}]

    def filters_stage(self, filters: list[FilterEntity] | None) -> list[MongoDocument]:
        if not filters:
            return []

        filters_pipeline: dict[str, Any] = {}
        for filter_entity in filters:
            if filter_entity.field not in ALLOWED_FILTERS:
                raise InvalidFilterError("Invalid field")

            if filter_entity.operator != FilterOperator.EQ:
                raise InvalidFilterError("Invalid operator")

            if filter_entity.field == "store_id":
                assert isinstance(filter_entity.value, str)
                filters_pipeline[filter_entity.field] = {
                    "$eq": uuid.UUID(filter_entity.value)
                }

            if filter_entity.field in {"category", "raw.name"}:
                assert isinstance(filter_entity.value, str)
                filters_pipeline[filter_entity.field] = {"$eq": filter_entity.value}

            if filter_entity.field == "pos_status":
                if filter_entity.value != POS_STATUS_ANOMALY:
                    raise InvalidFilterError("Invalid value")
                filters_pipeline["$expr"] = POS_STATUS_ANOMALY_EXPRESSION

        return [{"$match": filters_pipeline}]

    def sort_stage(self, sort: list[SortEntity] | None) -> list[MongoDocument]:
        # Override to accept embedded fields (remove field check)
        if not sort:
            return []

        order_map = {SortOrder.ASC: 1, SortOrder.DESC: -1}
        sort_pipeline = {}
        for sort_entity in sort:
            sort_pipeline[sort_entity.field] = order_map[sort_entity.order]

        return [{"$sort": sort_pipeline}]


class ArticleRepository(ArticleRepositoryProtocol):
    domain_entity_type = Article
    collection_name = "articles"
    searchable_fields = (
        "name",
        "category",
        "distributor",
        "details.origin.name",
        "details.color",
        "details.taste",
    )

    def __init__(
        self,
        database: AsyncDatabase[MongoDocument],
        session: AsyncClientSession | None = None,
    ) -> None:
        self.repository = ArticleMongoAdapter.from_binding(
            binding=self,
            database=database,
            session=session,
        )

    async def get_all(
        self,
        search: str | None = None,
        filters: list[FilterEntity] | None = None,
        sort: list[SortEntity] | None = None,
        pagination: Pagination | None = None,
    ) -> PaginatedResponse[Article]:
        return await self.repository.get_all(
            search=search,
            filters=filters,
            sort=sort,
            pagination=pagination,
        )

    async def get_by_ids(self, entity_ids: list[EntityId], /) -> list[Article]:
        cursor = self.repository.collection.find(
            filter={"_id": {"$in": entity_ids}},
            session=self.repository.session,
        )
        documents = await cursor.to_list()
        for document in documents:
            normalize_ids(document)
        return [Article.model_validate(document) for document in documents]

    async def get_by_id(self, entity_id: EntityId, /) -> Article | None:
        return await self.repository.get_by_id(entity_id)

    async def save(self, entity: Article) -> None:
        await self.repository.save(entity)

    async def update(self, entity: Article) -> None:
        await self.repository.update(entity)

    async def count(self, filters: list[FilterEntity] | None = None) -> int:
        count_pipeline = [*self.repository.filters_stage(filters), {"$count": "total"}]
        count_cursor = await self.repository.collection.aggregate(
            pipeline=count_pipeline,
            session=self.repository.session,
        )
        count_result = await count_cursor.try_next()
        return int(count_result["total"]) if count_result else 0

    async def save_many(self, entities: list[Article], /) -> None:
        if not entities:
            return

        db_entities = [
            self.repository.to_database_entity(entity) for entity in entities
        ]
        await self.repository.collection.insert_many(
            documents=db_entities,
            session=self.repository.session,
        )

    async def update_many(self, entities: list[Article], /) -> None:
        if not entities:
            return

        requests = [
            ReplaceOne(
                filter={"_id": entity.id},
                replacement=self.repository.to_database_entity(entity),
            )
            for entity in entities
        ]
        await self.repository.collection.bulk_write(
            requests=requests,
            ordered=False,
            session=self.repository.session,
        )

    async def delete_many(self, entities: list[Article], /) -> None:
        if not entities:
            return

        requests = [DeleteOne(filter={"_id": entity.id}) for entity in entities]
        await self.repository.collection.bulk_write(
            requests=requests,
            ordered=False,
            session=self.repository.session,
        )
