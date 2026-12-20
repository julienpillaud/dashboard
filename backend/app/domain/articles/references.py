from decimal import Decimal
from typing import NamedTuple

from cleanstack import EntityId

from app.domain.articles.entities.articles import Article
from app.domain.categories.entities import Category
from app.domain.context import ContextProtocol
from app.domain.exceptions import NotFoundError, UnprocessableContentError
from app.domain.stores.entities import Store
from app.domain.stores.use_cases import get_stores
from app.domain.taxes.entities import Tax


class ArticleReferences(NamedTuple):
    category: Category
    tax: Tax
    stores: list[Store]


class References(NamedTuple):
    categories: list[Category]
    taxes: list[Tax]
    stores: list[Store]

    def get_store_name(self, store_id: str) -> str:
        for store in self.stores:
            if str(store.id) == store_id:
                return store.name
        return store_id

    def get_category(self, name: str) -> Category | None:
        for category in self.categories:
            if category.name == name:
                return category
        return None

    def get_tax(self, rate: float) -> Tax | None:
        for tax in self.taxes:
            if tax.rate == rate:
                return tax
        return None

    def get_pos_category(self, store_id: str, pos_id: str) -> Category | None:
        for category in self.categories:
            pos_category = category.store_mapping.get(store_id)
            if pos_category is not None and pos_category.id == pos_id:
                return category
        return None

    def get_pos_tax(self, store_id: str, pos_id: str) -> Tax | None:
        for tax in self.taxes:
            pos_tax = tax.store_mapping.get(store_id)
            if pos_tax is not None and pos_tax.id == pos_id:
                return tax
        return None

    def get_article_references(
        self,
        category: str,
        tax_rate: float,
    ) -> ArticleReferences:
        category_entity = self.get_category(category)
        if not category_entity:
            raise NotFoundError(f"Category {category} not found")

        tax = self.get_tax(tax_rate)
        if not tax:
            raise NotFoundError(f"Tax {tax_rate} not found")

        return ArticleReferences(
            category=category_entity,
            tax=tax,
            stores=self.stores,
        )


async def get_references(context: ContextProtocol, /) -> References:
    stores = await get_stores(context)
    categories = await context.category_repository.get_all()
    taxes = await context.tax_repository.get_all()
    return References(categories=categories, taxes=taxes, stores=stores)


class StorePrice(NamedTuple):
    store: Store
    price: Decimal


def get_store_prices(
    stores: list[Store],
    prices: dict[EntityId, Decimal],
) -> list[StorePrice]:
    """Pair each store with its price, from the input of a creation or an update.

    A price must be given for every store: once paired, none can be missing.
    """
    missing_stores = [store.name for store in stores if store.id not in prices]
    if missing_stores:
        raise UnprocessableContentError(
            f"Missing price for stores: {', '.join(missing_stores)}"
        )

    return [StorePrice(store=store, price=prices[store.id]) for store in stores]


def get_current_store_prices(article: Article, stores: list[Store]) -> list[StorePrice]:
    """Pair each store with the price stored in the article."""
    store_prices = []
    for store in stores:
        price = article.store_mapping[str(store.id)].pos.price
        store_prices.append(StorePrice(store=store, price=price))

    return store_prices
