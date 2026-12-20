from typing import Protocol

from app.domain.articles.repository import ArticleRepositoryProtocol
from app.domain.categories.repository import CategoryRepositoryProtocol
from app.domain.inventories.repository import InventoryRepositoryProtocol
from app.domain.labels.repository import LabelBatchRepositoryProtocol
from app.domain.origins.repository import OriginRepositoryProtocol
from app.domain.orphans.repository import OrphanRepositoryProtocol
from app.domain.pricing.repository import PricingRuleRepositoryProtocol
from app.domain.protocols import OnlineShopManagerProtocol, POSManagerProtocol
from app.domain.refresh_tokens.repository import RefreshTokenRepositoryProtocol
from app.domain.stores.entities import Store
from app.domain.stores.repository import StoreRepositoryProtocol
from app.domain.taxes.repository import TaxRepositoryProtocol
from app.domain.users.repository import UserRepositoryProtocol


class ContextProtocol(Protocol):
    @property
    def user_repository(self) -> UserRepositoryProtocol: ...

    @property
    def refresh_token_repository(self) -> RefreshTokenRepositoryProtocol: ...

    @property
    def store_repository(self) -> StoreRepositoryProtocol: ...

    @property
    def tax_repository(self) -> TaxRepositoryProtocol: ...

    @property
    def category_repository(self) -> CategoryRepositoryProtocol: ...

    @property
    def pricing_rules_repository(self) -> PricingRuleRepositoryProtocol: ...

    @property
    def origin_repository(self) -> OriginRepositoryProtocol: ...

    @property
    def orphan_repository(self) -> OrphanRepositoryProtocol: ...

    @property
    def article_repository(self) -> ArticleRepositoryProtocol: ...

    @property
    def inventory_repository(self) -> InventoryRepositoryProtocol: ...

    @property
    def label_batch_repository(self) -> LabelBatchRepositoryProtocol: ...

    async def get_pos_manager(self, store: Store) -> POSManagerProtocol: ...

    async def get_online_shop_manager(
        self,
        store: Store,
    ) -> OnlineShopManagerProtocol: ...
