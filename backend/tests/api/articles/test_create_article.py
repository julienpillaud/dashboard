import uuid

from fastapi import status
from fastapi.testclient import TestClient

from app.domain.articles.entities.articles import ArticleInput
from tests.factories.factory import Factory
from tests.mocks.pos_manager import FakePOSManager


def test_create_article(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    data = factory.articles.build()
    article_input = ArticleInput(
        name=data.name,
        category=data.category,
        total_cost=data.total_cost,
        tax_rate=data.tax_rate,
        distributor=data.distributor,
        details=data.details,
        prices={
            uuid.UUID(store_id): store_article.pos.price
            for store_id, store_article in data.store_mapping.items()
        },
    )

    response = client.post("/api/articles", json=article_input.model_dump(mode="json"))

    assert response.status_code == status.HTTP_201_CREATED
    result = response.json()
    assert result["name"] == article_input.name
    assert result["category"] == article_input.category
    assert result["total_cost"] == float(article_input.total_cost)
    assert result["tax_rate"] == article_input.tax_rate
    assert result["distributor"] == article_input.distributor
    assert result["status"] == "hidden"

    # One POS article per store
    assert len(fake_pos_manager.articles) == len(article_input.prices)
    for pos_article in fake_pos_manager.articles:
        assert pos_article.name == article_input.name

    for store_id, price in article_input.prices.items():
        pos_article = result["store_mapping"][str(store_id)]["pos"]
        assert pos_article["status"] == "synced"
        assert pos_article["price"] == float(price)
        assert pos_article["raw"]["full_price"] == float(price)


def test_create_article_when_the_pos_cannot_be_reached(
    factory: Factory,
    tokens: None,
    client: TestClient,
    fake_pos_manager: FakePOSManager,
) -> None:
    data = factory.articles.build()
    prices = {}
    for store_id, store_article in data.store_mapping.items():
        prices[uuid.UUID(store_id)] = store_article.pos.price
    article_input = ArticleInput(
        name=data.name,
        category=data.category,
        total_cost=data.total_cost,
        tax_rate=data.tax_rate,
        distributor=data.distributor,
        details=data.details,
        prices=prices,
    )
    fake_pos_manager.unreachable = True

    response = client.post("/api/articles", json=article_input.model_dump(mode="json"))

    # Saved, to be created in the POS later
    assert response.status_code == status.HTTP_201_CREATED
    result = response.json()
    assert fake_pos_manager.articles == []
    for store_id in article_input.prices:
        pos_article = result["store_mapping"][str(store_id)]["pos"]
        assert pos_article["status"] == "not_created"
        assert pos_article["raw"] is None
