from decimal import Decimal

import pytest

from app.domain.articles.entities.pos import PosAction, PosTask
from app.domain.articles.pos import check_pos_references
from app.domain.articles.references import ArticleReferences
from app.domain.exceptions import UnprocessableContentError
from app.domain.stores.entities import Store
from tests.factories.categories import generate_category
from tests.factories.stores import generate_store
from tests.factories.taxes import generate_tax

PRICE = Decimal("30.00")


def build_tasks(stores: list[Store]) -> list[PosTask]:
    return [
        PosTask(store=store, action=PosAction.UPDATE, price=PRICE) for store in stores
    ]


def test_everything_exists_in_the_pos() -> None:
    stores = [generate_store() for _ in range(3)]
    references = ArticleReferences(
        category=generate_category(stores=stores),
        tax=generate_tax(stores=stores),
        stores=stores,
    )

    check_pos_references(tasks=build_tasks(stores), references=references)


def test_category_missing_in_a_store_to_call() -> None:
    stores = [generate_store() for _ in range(3)]
    references = ArticleReferences(
        category=generate_category(stores=stores[:2]),
        tax=generate_tax(stores=stores),
        stores=stores,
    )

    with pytest.raises(UnprocessableContentError, match=stores[2].name):
        check_pos_references(tasks=build_tasks(stores), references=references)


def test_tax_missing_in_a_store_to_call() -> None:
    stores = [generate_store() for _ in range(3)]
    references = ArticleReferences(
        category=generate_category(stores=stores),
        tax=generate_tax(stores=stores[1:]),
        stores=stores,
    )

    with pytest.raises(UnprocessableContentError, match=stores[0].name):
        check_pos_references(tasks=build_tasks(stores), references=references)


def test_store_without_task_is_not_checked() -> None:
    stores = [generate_store() for _ in range(3)]
    references = ArticleReferences(
        category=generate_category(stores=stores[:2]),
        tax=generate_tax(stores=stores[:2]),
        stores=stores,
    )

    # Nothing to do in the third store: its missing ids do not matter
    check_pos_references(tasks=build_tasks(stores[:2]), references=references)
