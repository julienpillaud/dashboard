from decimal import Decimal

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.pos import (
    PosAction,
    POSAPIResult,
    POSResultStatus,
    PosTask,
    RawArticle,
)
from app.domain.articles.entities.sync import SyncStatus
from app.domain.stores.entities import Store
from tests.factories.articles import generate_article, generate_raw_article
from tests.factories.categories import generate_category
from tests.factories.stores import generate_store
from tests.factories.taxes import generate_tax

OLD_PRICE = Decimal("30.00")
NEW_PRICE = Decimal("32.00")


def build_article(store: Store, status: SyncStatus) -> Article:
    return generate_article(
        stores=[store],
        tax=generate_tax(stores=[store]),
        category=generate_category(stores=[store]),
        price=OLD_PRICE,
        status=status,
    )


def success(raw: RawArticle) -> POSAPIResult[RawArticle]:
    return POSAPIResult(status=POSResultStatus.SUCCESS, data=raw)


FAILURE: POSAPIResult[RawArticle] = POSAPIResult(
    status=POSResultStatus.FAILED,
    data=None,
)


def test_creation_succeeded() -> None:
    store = generate_store()
    article = build_article(store, SyncStatus.NOT_CREATED)
    raw = generate_raw_article()
    task = PosTask(store=store, action=PosAction.CREATE, price=NEW_PRICE)

    article.apply_pos_result(task=task, result=success(raw))

    pos_article = article.store_mapping[str(store.id)].pos
    assert pos_article.status == SyncStatus.SYNCED
    assert pos_article.price == NEW_PRICE
    assert pos_article.raw == raw


def test_creation_failed_again() -> None:
    store = generate_store()
    article = build_article(store, SyncStatus.NOT_CREATED)
    task = PosTask(store=store, action=PosAction.CREATE, price=NEW_PRICE)

    article.apply_pos_result(task=task, result=FAILURE)

    pos_article = article.store_mapping[str(store.id)].pos
    assert pos_article.status == SyncStatus.NOT_CREATED
    assert pos_article.raw is None


def test_update_succeeded() -> None:
    store = generate_store()
    article = build_article(store, SyncStatus.OUT_OF_SYNC)
    raw = generate_raw_article()
    task = PosTask(store=store, action=PosAction.UPDATE, price=NEW_PRICE)

    article.apply_pos_result(task=task, result=success(raw))

    pos_article = article.store_mapping[str(store.id)].pos
    assert pos_article.status == SyncStatus.SYNCED
    assert pos_article.price == NEW_PRICE
    assert pos_article.raw == raw


def test_update_failed_keeps_the_new_price() -> None:
    store = generate_store()
    article = build_article(store, SyncStatus.SYNCED)
    old_raw = article.store_mapping[str(store.id)].pos.raw
    task = PosTask(store=store, action=PosAction.UPDATE, price=NEW_PRICE)

    article.apply_pos_result(task=task, result=FAILURE)

    pos_article = article.store_mapping[str(store.id)].pos
    assert pos_article.status == SyncStatus.OUT_OF_SYNC
    # The app keeps the wanted price, raw keeps what the POS still has
    assert pos_article.price == NEW_PRICE
    assert pos_article.raw == old_raw
