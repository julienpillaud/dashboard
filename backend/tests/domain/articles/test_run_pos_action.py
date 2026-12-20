from decimal import Decimal

import pytest

from app.domain.articles.entities.articles import Article
from app.domain.articles.entities.pos import PosAction, POSResultStatus, PosTask
from app.domain.articles.pos import run_pos_action
from app.domain.articles.references import ArticleReferences
from app.domain.context import ContextProtocol
from app.domain.stores.entities import Store
from tests.factories.articles import generate_article
from tests.factories.categories import generate_category
from tests.factories.stores import generate_store
from tests.factories.taxes import generate_tax
from tests.mocks.pos_manager import FakePOSManager

pytestmark = pytest.mark.anyio

NEW_PRICE = Decimal("32.00")


def build(stores: list[Store]) -> tuple[Article, ArticleReferences]:
    category = generate_category(stores=stores)
    tax = generate_tax(stores=stores)
    article = generate_article(stores=stores, tax=tax, category=category)
    return article, ArticleReferences(category=category, tax=tax, stores=stores)


async def test_create(context: ContextProtocol, pos_manager: FakePOSManager) -> None:
    store = generate_store()
    article, references = build([store])
    task = PosTask(store=store, action=PosAction.CREATE, price=NEW_PRICE)

    result = await run_pos_action(
        context,
        article=article,
        references=references,
        task=task,
    )

    assert result.status == POSResultStatus.SUCCESS
    assert [raw.name for raw in pos_manager.articles] == [article.name]
    assert pos_manager.articles[0].full_price == NEW_PRICE


async def test_update(context: ContextProtocol, pos_manager: FakePOSManager) -> None:
    store = generate_store()
    article, references = build([store])
    raw = article.store_mapping[str(store.id)].pos.raw
    assert raw is not None
    pos_manager.add_articles([raw])
    task = PosTask(store=store, action=PosAction.UPDATE, price=NEW_PRICE)

    result = await run_pos_action(
        context,
        article=article,
        references=references,
        task=task,
    )

    assert result.status == POSResultStatus.SUCCESS
    assert pos_manager.update_calls == [raw.id]
    assert result.data is not None
    assert result.data.full_price == float(NEW_PRICE)
