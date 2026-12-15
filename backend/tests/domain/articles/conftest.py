from typing import cast

import pytest

from app.domain.context import ContextProtocol
from tests.mocks.context import PosOnlyContext
from tests.mocks.pos_manager import FakePOSManager


@pytest.fixture
def pos_manager() -> FakePOSManager:
    return FakePOSManager()


@pytest.fixture
def context(pos_manager: FakePOSManager) -> ContextProtocol:
    return cast(ContextProtocol, PosOnlyContext(pos_manager))
