from cleanstack import EntityId
from cleanstack.mongo import AsyncMongoRepository, MongoDocument
from pymongo.asynchronous.client_session import AsyncClientSession
from pymongo.asynchronous.database import AsyncDatabase

from app.domain.orphans.entities import OrphanArticle
from app.domain.orphans.repository import OrphanRepositoryProtocol


class OrphanRepository(OrphanRepositoryProtocol):
    domain_entity_type = OrphanArticle
    collection_name = "orphans"
    searchable_fields = ()

    def __init__(
        self,
        database: AsyncDatabase[MongoDocument],
        session: AsyncClientSession | None = None,
    ) -> None:
        self.repository = AsyncMongoRepository[OrphanArticle].from_binding(
            binding=self,
            database=database,
            session=session,
        )

    async def get_all(self) -> list[OrphanArticle]:
        cursor = self.repository.collection.find(
            sort=[("store_name", 1), ("name", 1)],
            session=self.repository.session,
        )
        items = await cursor.to_list()
        return [self.repository.to_domain_entity(item) for item in items]

    async def get_by_id(self, entity_id: EntityId, /) -> OrphanArticle | None:
        return await self.repository.get_by_id(entity_id)

    async def get_store_orphans(self, store_id: EntityId) -> list[OrphanArticle]:
        cursor = self.repository.collection.find(
            filter={"store_id": store_id},
            session=self.repository.session,
        )
        items = await cursor.to_list()
        return [self.repository.to_domain_entity(item) for item in items]

    async def delete(self, entity: OrphanArticle, /) -> None:
        await self.repository.remove(entity)

    async def replace_store_orphans(
        self,
        store_id: EntityId,
        orphans: list[OrphanArticle],
    ) -> None:
        """Replace the orphans of a store with the ones just found in its POS."""
        await self.repository.collection.delete_many(
            filter={"store_id": store_id},
            session=self.repository.session,
        )
        if not orphans:
            return

        db_entities = [self.repository.to_database_entity(orphan) for orphan in orphans]
        await self.repository.collection.insert_many(
            documents=db_entities,
            session=self.repository.session,
        )
