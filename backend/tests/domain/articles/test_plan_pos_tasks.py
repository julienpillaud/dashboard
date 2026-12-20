from decimal import Decimal

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.pos import PosAction, PosTask
from app.domain.articles.entities.sync import SyncStatus
from app.domain.articles.pos import plan_pos_tasks
from app.domain.articles.references import StorePrice
from app.domain.stores.entities import Store
from tests.factories.articles import generate_article
from tests.factories.categories import generate_category
from tests.factories.stores import generate_store
from tests.factories.taxes import generate_tax

PRICE = Decimal("30.00")
OTHER_PRICE = Decimal("32.00")


def build_article(stores: list[Store]) -> Article:
    # Synced in every store, at PRICE
    return generate_article(
        stores=stores,
        tax=generate_tax(stores=stores),
        category=generate_category(stores=stores),
        price=PRICE,
    )


def set_status(article: Article, store: Store, status: SyncStatus) -> None:
    article.store_mapping[str(store.id)].pos.status = status


def same_prices(stores: list[Store]) -> list[StorePrice]:
    return [StorePrice(store=store, price=PRICE) for store in stores]


def test_nothing_to_do_when_synced_without_changes() -> None:
    stores = [generate_store() for _ in range(3)]
    article = build_article(stores)

    tasks = plan_pos_tasks(
        article=article,
        store_prices=same_prices(stores),
        has_pos_changes=False,
    )

    assert tasks == []


def test_one_task_per_store_with_an_issue() -> None:
    stores = [generate_store() for _ in range(3)]
    article = build_article(stores)
    set_status(article, stores[0], SyncStatus.NOT_CREATED)
    set_status(article, stores[1], SyncStatus.OUT_OF_SYNC)

    tasks = plan_pos_tasks(
        article=article,
        store_prices=same_prices(stores),
        has_pos_changes=False,
    )

    assert tasks == [
        PosTask(store=stores[0], action=PosAction.CREATE, price=PRICE),
        PosTask(store=stores[1], action=PosAction.UPDATE, price=PRICE),
    ]


def test_update_every_store_when_a_pos_field_changed() -> None:
    stores = [generate_store() for _ in range(3)]
    article = build_article(stores)

    tasks = plan_pos_tasks(
        article=article,
        store_prices=same_prices(stores),
        has_pos_changes=True,
    )

    assert [task.action for task in tasks] == [PosAction.UPDATE] * len(stores)


def test_update_only_the_store_whose_price_changed() -> None:
    stores = [generate_store() for _ in range(3)]
    article = build_article(stores)
    prices = [*same_prices(stores[:2]), StorePrice(store=stores[2], price=OTHER_PRICE)]

    tasks = plan_pos_tasks(
        article=article,
        store_prices=prices,
        has_pos_changes=False,
    )

    assert tasks == [
        PosTask(store=stores[2], action=PosAction.UPDATE, price=OTHER_PRICE)
    ]


def test_create_in_every_store_for_a_new_article() -> None:
    # New article: never sent to any POS yet
    stores = [generate_store() for _ in range(3)]
    article = build_article(stores=[])

    tasks = plan_pos_tasks(
        article=article,
        store_prices=same_prices(stores),
        has_pos_changes=True,
    )

    assert tasks == [
        PosTask(store=store, action=PosAction.CREATE, price=PRICE) for store in stores
    ]
