"""Context using a simulated POS instead of Tactill (development only).

Enabled with POS_MODE=fake: only get_pos_manager differs from the real Context.
"""

from app.core.context import Context
from app.core.protocols import UnitOfWorkProtocol
from app.domain.protocols import POSManagerProtocol
from app.domain.stores.entities import Store
from app.infrastructure.fake_pos.manager import (
    FakePOSManager,
    get_fake_pos_database_name,
)
from app.infrastructure.mongo.uow import MongoUnitOfWork
from app.infrastructure.tactill.factory import TactillClientFactory


class FakeContext(Context):
    async def get_pos_manager(self, store: Store) -> POSManagerProtocol:
        database_name = get_fake_pos_database_name(store.slug)
        return FakePOSManager(database=self.resource.client[database_name])


class FakeContextProvider:
    def __init__(self, tactill_factory: TactillClientFactory) -> None:
        self.tactill_factory = tactill_factory

    def __call__(self, uow: UnitOfWorkProtocol) -> FakeContext:
        if not isinstance(uow, MongoUnitOfWork):
            raise RuntimeError()

        return FakeContext(uow=uow, tactill_factory=self.tactill_factory)
