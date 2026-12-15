from decimal import Decimal

import pytest

from app.domain.articles.entities import PosAction, PosArticle, POSStatus

PRICE = Decimal("30.00")
OTHER_PRICE = Decimal("32.00")


# One line per case: status, changes sent to the POS, new price → action
@pytest.mark.parametrize(
    ("status", "has_pos_changes", "price", "expected"),
    [
        (POSStatus.NOT_CREATED, False, PRICE, PosAction.CREATE),
        (POSStatus.NOT_CREATED, True, OTHER_PRICE, PosAction.CREATE),
        (POSStatus.OUT_OF_SYNC, False, PRICE, PosAction.UPDATE),
        (POSStatus.OUT_OF_SYNC, True, OTHER_PRICE, PosAction.UPDATE),
        (POSStatus.SYNCED, True, PRICE, PosAction.UPDATE),
        (POSStatus.SYNCED, False, OTHER_PRICE, PosAction.UPDATE),
        (POSStatus.SYNCED, False, PRICE, PosAction.NONE),
    ],
)
def test_required_action(
    status: POSStatus,
    has_pos_changes: bool,
    price: Decimal,
    expected: PosAction,
) -> None:
    pos_article = PosArticle(store_name="Store", price=PRICE, status=status, raw=None)

    action = pos_article.required_action(price=price, has_pos_changes=has_pos_changes)

    assert action == expected
