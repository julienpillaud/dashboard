import json
from collections.abc import Callable

import httpx2
import pytest
from wizishop import AsyncWiziShopClient
from wizishop.entities.account import Account

from app.domain.protocols import OnlineShopRejectedError, OnlineShopUnavailableError
from app.infrastructure.wizishop.manager import WizishopManager

pytestmark = pytest.mark.anyio

STOCK = 12
# One product per page
PAGES = 2
ACCOUNT = Account.model_validate({"account_id": 1, "default_shop_id": 1, "token": "t"})


def build_manager(
    handler: Callable[[httpx2.Request], httpx2.Response],
) -> WizishopManager:
    # A fake Wizishop server: no call leaves the test
    transport = httpx2.MockTransport(handler=handler)
    http_client = httpx2.AsyncClient(transport=transport)
    client = AsyncWiziShopClient(http_client=http_client, account=ACCOUNT)
    return WizishopManager(client=client)


def build_product(product_id: int) -> dict[str, object]:
    return {
        "id": str(product_id),
        "sku": f"sku-{product_id}",
        "label": f"Product {product_id}",
        "stock": product_id,
        "status": "hidden",
    }


async def test_get_articles_reads_every_page() -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        page = int(request.url.params["page"])
        return httpx2.Response(
            status_code=200,
            json={
                "page": page,
                "limit": 100,
                "pages": PAGES,
                "total": PAGES,
                "results": [build_product(product_id=page)],
            },
        )

    manager = build_manager(handler=handler)

    articles = await manager.get_articles()

    assert len(articles) == PAGES
    assert articles[0].sku == "sku-1"
    assert articles[1].sku == "sku-2"
    assert articles[0].label == "Product 1"
    assert articles[0].stock == 1
    assert articles[0].status == "hidden"


async def test_update_stock_sends_the_stock_of_the_sku() -> None:
    requests: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        requests.append(request)
        return httpx2.Response(status_code=200, json={"sku": "sku-1", "stock": STOCK})

    manager = build_manager(handler=handler)

    await manager.update_stock(sku="sku-1", stock=STOCK)

    assert len(requests) == 1
    assert requests[0].method == "PUT"
    assert requests[0].url.path.endswith("/skus/sku-1")
    assert json.loads(requests[0].content)["stock"] == STOCK


@pytest.mark.parametrize(
    ("status_code", "error_type"),
    [(400, OnlineShopRejectedError), (503, OnlineShopUnavailableError)],
)
async def test_errors_are_translated(
    status_code: int,
    error_type: type[Exception],
) -> None:
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(status_code=status_code, text="error")

    manager = build_manager(handler=handler)

    with pytest.raises(error_type):
        await manager.get_articles()
    with pytest.raises(error_type):
        await manager.update_stock(sku="sku-1", stock=STOCK)
