from collections.abc import Iterator

import httpx2
import pytest

from tests.mocks.context import MockContextProvider
from tests.mocks.online_shop_manager import FakeOnlineShopManager
from tests.mocks.pos_manager import FakePOSManager


@pytest.fixture(scope="session")
def fake_pos_manager() -> FakePOSManager:
    return FakePOSManager()


@pytest.fixture(autouse=True)
def _reset_fake_pos_manager(fake_pos_manager: FakePOSManager) -> Iterator[None]:
    yield
    fake_pos_manager.reset()


@pytest.fixture(scope="session")
def fake_online_shop_manager() -> FakeOnlineShopManager:
    return FakeOnlineShopManager()


@pytest.fixture(autouse=True)
def _reset_fake_online_shop_manager(
    fake_online_shop_manager: FakeOnlineShopManager,
) -> Iterator[None]:
    yield
    fake_online_shop_manager.reset()


@pytest.fixture(scope="session")
def context_provider(
    fake_pos_manager: FakePOSManager,
    fake_online_shop_manager: FakeOnlineShopManager,
) -> MockContextProvider:
    return MockContextProvider(
        http_client=httpx2.AsyncClient(),
        pos_manager=fake_pos_manager,
        online_shop_manager=fake_online_shop_manager,
    )
