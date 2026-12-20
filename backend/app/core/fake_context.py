"""Context using a simulated POS and online shop (development only).

Enabled with POS_MODE=fake: only get_pos_manager and get_online_shop_manager
differ from the real Context.
"""

import httpx2

from app.core.context import Context
from app.core.protocols import UnitOfWorkProtocol
from app.domain.protocols import OnlineShopManagerProtocol, POSManagerProtocol
from app.domain.stores.entities import Store
from app.infrastructure.fake_online_shop.manager import (
    FakeOnlineShopManager,
    get_fake_online_shop_database_name,
)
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

    async def get_online_shop_manager(self, store: Store) -> OnlineShopManagerProtocol:
        database_name = get_fake_online_shop_database_name(store.slug)
        return FakeOnlineShopManager(database=self.resource.client[database_name])


class FakeContextProvider:
    def __init__(
        self,
        tactill_factory: TactillClientFactory,
        http_client: httpx2.AsyncClient,
    ) -> None:
        self.tactill_factory = tactill_factory
        self.http_client = http_client

    def __call__(self, uow: UnitOfWorkProtocol) -> FakeContext:
        if not isinstance(uow, MongoUnitOfWork):
            raise RuntimeError()

        return FakeContext(
            uow=uow,
            tactill_factory=self.tactill_factory,
            http_client=self.http_client,
        )
