from functools import cached_property

import httpx2
from tactill.exceptions import TactillError
from wizishop import AsyncWiziShopClient
from wizishop.exceptions import WiziShopError

from app.core.protocols import UnitOfWorkProtocol
from app.domain.articles.repository import ArticleRepositoryProtocol
from app.domain.categories.repository import CategoryRepositoryProtocol
from app.domain.context import ContextProtocol
from app.domain.inventories.repository import InventoryRepositoryProtocol
from app.domain.labels.repository import LabelBatchRepositoryProtocol
from app.domain.origins.repository import OriginRepositoryProtocol
from app.domain.orphans.repository import OrphanRepositoryProtocol
from app.domain.pricing.repository import PricingRuleRepositoryProtocol
from app.domain.protocols import (
    OnlineShopError,
    OnlineShopManagerProtocol,
    POSError,
    POSManagerProtocol,
)
from app.domain.refresh_tokens.repository import RefreshTokenRepositoryProtocol
from app.domain.stores.entities import Store
from app.domain.stores.repository import StoreRepositoryProtocol
from app.domain.taxes.repository import TaxRepositoryProtocol
from app.domain.users.repository import UserRepositoryProtocol
from app.infrastructure.mongo.repositories.articles import ArticleRepository
from app.infrastructure.mongo.repositories.categories import CategoryRepository
from app.infrastructure.mongo.repositories.inventories import InventoryRepository
from app.infrastructure.mongo.repositories.labels import LabelBatchRepository
from app.infrastructure.mongo.repositories.origins import OriginRepository
from app.infrastructure.mongo.repositories.orphans import OrphanRepository
from app.infrastructure.mongo.repositories.pricing_rules import PricingRuleRepository
from app.infrastructure.mongo.repositories.refresh_tokens import RefreshTokenRepository
from app.infrastructure.mongo.repositories.stores import StoreRepository
from app.infrastructure.mongo.repositories.taxes import TaxRepository
from app.infrastructure.mongo.repositories.users import UserRepository
from app.infrastructure.mongo.uow import MongoUnitOfWork
from app.infrastructure.tactill.factory import TactillClientFactory
from app.infrastructure.tactill.manager import TactillManager
from app.infrastructure.wizishop.manager import WizishopManager


class Context(ContextProtocol):
    def __init__(
        self,
        uow: MongoUnitOfWork,
        tactill_factory: TactillClientFactory,
        http_client: httpx2.AsyncClient,
    ) -> None:
        self.resource = uow.resource
        self.database = uow.resource.database
        self.session = uow.session
        self.tactill_factory = tactill_factory
        self.http_client = http_client

    @cached_property
    def user_repository(self) -> UserRepositoryProtocol:
        return UserRepository(database=self.database, session=self.session)

    @cached_property
    def refresh_token_repository(self) -> RefreshTokenRepositoryProtocol:
        return RefreshTokenRepository(database=self.database, session=self.session)

    @cached_property
    def store_repository(self) -> StoreRepositoryProtocol:
        return StoreRepository(database=self.database, session=self.session)

    @cached_property
    def tax_repository(self) -> TaxRepositoryProtocol:
        return TaxRepository(database=self.database, session=self.session)

    @cached_property
    def category_repository(self) -> CategoryRepositoryProtocol:
        return CategoryRepository(database=self.database, session=self.session)

    @cached_property
    def pricing_rules_repository(self) -> PricingRuleRepositoryProtocol:
        return PricingRuleRepository(database=self.database, session=self.session)

    @cached_property
    def origin_repository(self) -> OriginRepositoryProtocol:
        return OriginRepository(database=self.database, session=self.session)

    @cached_property
    def orphan_repository(self) -> OrphanRepositoryProtocol:
        return OrphanRepository(database=self.database, session=self.session)

    @cached_property
    def article_repository(self) -> ArticleRepositoryProtocol:
        return ArticleRepository(database=self.database, session=self.session)

    @cached_property
    def inventory_repository(self) -> InventoryRepositoryProtocol:
        return InventoryRepository(database=self.database, session=self.session)

    @cached_property
    def label_batch_repository(self) -> LabelBatchRepositoryProtocol:
        return LabelBatchRepository(database=self.database, session=self.session)

    async def get_pos_manager(self, store: Store) -> POSManagerProtocol:
        # Copies of the database have no API keys (see dev/db_local.py)
        if not store.pos.api_key:
            raise RuntimeError(
                f"No POS API key for store {store.name}: use POS_MODE=fake"
            )

        try:
            client = await self.tactill_factory.get(store.pos.api_key)
        except TactillError as error:
            raise POSError(str(error)) from error
        return TactillManager(client=client)

    async def get_online_shop_manager(self, store: Store) -> OnlineShopManagerProtocol:
        online_shop = store.online_shop
        if online_shop is None:
            raise RuntimeError(f"No online shop for store {store.name}")
        # Copies of the database have no online shop password (see dev/db_local.py)
        if not online_shop.password:
            raise RuntimeError(f"No online shop password for store {store.name}")

        try:
            # A new login each time: the package never renews its token
            # (a token lasts 30 days), so a kept client would fail once it expires
            client = await AsyncWiziShopClient.create(
                username=online_shop.username,
                password=online_shop.password,
                http_client=self.http_client,
            )
        except WiziShopError as error:
            raise OnlineShopError(str(error)) from error
        return WizishopManager(client=client)


class ContextProvider:
    def __init__(
        self,
        tactill_factory: TactillClientFactory,
        http_client: httpx2.AsyncClient,
    ) -> None:
        self.tactill_factory = tactill_factory
        self.http_client = http_client

    def __call__(self, uow: UnitOfWorkProtocol) -> Context:
        if not isinstance(uow, MongoUnitOfWork):
            raise RuntimeError()

        return Context(
            uow=uow,
            tactill_factory=self.tactill_factory,
            http_client=self.http_client,
        )
