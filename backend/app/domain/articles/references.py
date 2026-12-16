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


class StorePrice(NamedTuple):
    """A store with the price of the article in it."""

    store: Store
    price: Decimal


async def get_article_references(
    context: ContextProtocol,
    /,
    category: str,
    tax_rate: float,
) -> ArticleReferences:
    category_entity = await context.category_repository.get_by_name(name=category)
    if not category_entity:
        raise NotFoundError(f"Category {category} not found")

    tax = await context.tax_repository.get_by_rate(rate=tax_rate)
    if not tax:
        raise NotFoundError(f"Tax {tax_rate} not found")

    stores = await get_stores(context)

    return ArticleReferences(
        category=category_entity,
        tax=tax,
        stores=stores,
    )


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


def get_current_store_prices(
    article: Article,
    stores: list[Store],
) -> list[StorePrice]:
    """Pair each store with the price stored in the article."""
    store_prices = []
    for store in stores:
        price = article.store_mapping[str(store.id)].price
        store_prices.append(StorePrice(store=store, price=price))

    return store_prices
