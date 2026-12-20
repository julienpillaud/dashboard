import httpx2

from app.core.context import Context
from app.core.protocols import UnitOfWorkProtocol
from app.domain.protocols import OnlineShopManagerProtocol, POSError, POSManagerProtocol
from app.domain.stores.entities import Store
from app.infrastructure.mongo.uow import MongoUnitOfWork
from app.infrastructure.tactill.factory import TactillClientFactory
from tests.mocks.online_shop_manager import FakeOnlineShopManager
from tests.mocks.pos_manager import FakePOSManager


class MockContext(Context):
    def __init__(
        self,
        http_client: httpx2.AsyncClient,
        uow: MongoUnitOfWork,
        pos_manager: FakePOSManager,
        online_shop_manager: FakeOnlineShopManager,
    ) -> None:
        super().__init__(
            uow=uow,
            tactill_factory=TactillClientFactory(http_client),
            http_client=http_client,
        )
        self._pos_manager = pos_manager
        self._online_shop_manager = online_shop_manager

    async def get_pos_manager(self, store: Store) -> POSManagerProtocol:
        # As the real context when the connection to Tactill fails
        if self._pos_manager.unreachable:
            raise POSError("POS unreachable")
        return self._pos_manager

    async def get_online_shop_manager(self, store: Store) -> OnlineShopManagerProtocol:
        return self._online_shop_manager


class MockContextProvider:
    def __init__(
        self,
        http_client: httpx2.AsyncClient,
        pos_manager: FakePOSManager,
        online_shop_manager: FakeOnlineShopManager,
    ) -> None:
        self.http_client = http_client
        self.pos_manager = pos_manager
        self.online_shop_manager = online_shop_manager

    def __call__(self, uow: UnitOfWorkProtocol) -> MockContext:
        if not isinstance(uow, MongoUnitOfWork):
            raise RuntimeError()

        return MockContext(
            http_client=self.http_client,
            uow=uow,
            pos_manager=self.pos_manager,
            online_shop_manager=self.online_shop_manager,
        )


class ContextProviderOverride:
    def __init__(self, context_provider: MockContextProvider) -> None:
        self.context_provider = context_provider

    def __call__(self) -> MockContextProvider:
        return self.context_provider


class PosOnlyContext:
    """Context for domain tests that only need the POS of a store."""

    def __init__(self, pos_manager: FakePOSManager) -> None:
        self.pos_manager = pos_manager

    async def get_pos_manager(self, store: Store) -> POSManagerProtocol:
        return self.pos_manager
