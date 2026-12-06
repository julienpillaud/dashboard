from cleanstack import EntityId
from cleanstack.mongo import AsyncMongoRepository, MongoDocument
from cleanstack.mongo.utils import normalize_ids
from pymongo import DESCENDING
from pymongo.asynchronous.client_session import AsyncClientSession
from pymongo.asynchronous.database import AsyncDatabase

from app.domain.labels.entities import LabelBatch
from app.domain.labels.repository import LabelBatchRepositoryProtocol


class LabelBatchRepository(LabelBatchRepositoryProtocol):
    domain_entity_type = LabelBatch
    collection_name = "label_batches"
    searchable_fields = ()

    def __init__(
        self,
        database: AsyncDatabase[MongoDocument],
        session: AsyncClientSession | None = None,
    ) -> None:
        self.repository = AsyncMongoRepository[LabelBatch].from_binding(
            binding=self,
            database=database,
            session=session,
        )

    async def get_all(self) -> list[LabelBatch]:
        cursor = self.repository.collection.find(
            sort=[("created_at", DESCENDING)],
            session=self.repository.session,
        )
        documents = await cursor.to_list()
        for document in documents:
            normalize_ids(document)
        return [LabelBatch.model_validate(document) for document in documents]

    async def get_by_id(self, entity_id: EntityId, /) -> LabelBatch | None:
        return await self.repository.get_by_id(entity_id)

    async def save(self, entity: LabelBatch, /) -> None:
        await self.repository.save(entity)
