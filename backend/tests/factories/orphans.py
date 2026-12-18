import uuid
from decimal import Decimal
from typing import Any

from cleanstack.factories.mongo.synchronous import BaseMongoFactory
from cleanstack.mongo import MongoDocument, SyncMongoRepository
from pymongo.synchronous.client_session import ClientSession
from pymongo.synchronous.database import Database

from app.domain.entities import normalize_datetime
from app.domain.orphans.entities import OrphanArticle
from tests.factories.fake import faker
from tests.factories.utils import generate_raw_id


class OrphanRepository:
    domain_entity_type = OrphanArticle
    collection_name = "orphans"
    searchable_fields = ()

    def __init__(
        self,
        database: Database[MongoDocument],
        session: ClientSession | None = None,
    ) -> None:
        self.repository = SyncMongoRepository[OrphanArticle].from_binding(
            binding=self,
            database=database,
            session=session,
        )

    def save(self, entity: OrphanArticle, /) -> None:
        self.repository.save(entity)


def generate_orphan(**kwargs: Any) -> OrphanArticle:  # noqa: ANN401
    return OrphanArticle(
        id=uuid.uuid7(),
        store_id=kwargs.get("store_id", uuid.uuid7()),
        store_name=kwargs.get("store_name", faker.city()),
        pos_id=kwargs.get("pos_id", generate_raw_id()),
        name=kwargs.get("name", faker.word()),
        category=kwargs.get("category", faker.word()),
        price=kwargs.get("price", Decimal("12.50")),
        stock_quantity=kwargs.get("stock_quantity", faker.random_int(min=0, max=500)),
        barcode=kwargs.get("barcode", faker.ean13()),
        created_at=kwargs.get("created_at", normalize_datetime(faker.date_time())),
    )


class OrphanFactory(BaseMongoFactory[OrphanArticle]):
    def build(self, **kwargs: Any) -> OrphanArticle:  # noqa: ANN401
        return generate_orphan(**kwargs)

    @property
    def _repository(self) -> OrphanRepository:
        return OrphanRepository(database=self.database)
