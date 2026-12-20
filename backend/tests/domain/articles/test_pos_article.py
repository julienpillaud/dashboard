from decimal import Decimal

import pytest

from app.domain.articles.entities.pos import (
    PosAction,
    PosArticle,
    PosField,
    PosValues,
    RawArticle,
)
from app.domain.articles.entities.sync import SyncStatus
from tests.factories.articles import generate_raw_article

PRICE = Decimal("30.00")
OTHER_PRICE = Decimal("32.00")


# One line per case: status, changes sent to the POS, new price → action
@pytest.mark.parametrize(
    ("status", "has_pos_changes", "price", "expected"),
    [
        (SyncStatus.NOT_CREATED, False, PRICE, PosAction.CREATE),
        (SyncStatus.NOT_CREATED, True, OTHER_PRICE, PosAction.CREATE),
        (SyncStatus.OUT_OF_SYNC, False, PRICE, PosAction.UPDATE),
        (SyncStatus.OUT_OF_SYNC, True, OTHER_PRICE, PosAction.UPDATE),
        (SyncStatus.SYNCED, True, PRICE, PosAction.UPDATE),
        (SyncStatus.SYNCED, False, OTHER_PRICE, PosAction.UPDATE),
        (SyncStatus.SYNCED, False, PRICE, PosAction.NONE),
        (SyncStatus.DRIFTED, False, PRICE, PosAction.UPDATE),
        (SyncStatus.DELETED, False, PRICE, PosAction.CREATE),
        (SyncStatus.DELETED, True, OTHER_PRICE, PosAction.CREATE),
    ],
)
def test_required_action(
    status: SyncStatus,
    has_pos_changes: bool,
    price: Decimal,
    expected: PosAction,
) -> None:
    pos_article = PosArticle(price=PRICE, status=status, raw=None)

    action = pos_article.required_action(price=price, has_pos_changes=has_pos_changes)

    assert action == expected


EXPECTED = PosValues(
    name="Whisky X",
    price=PRICE,
    category_id="category-1",
    tax_id="tax-1",
)


def matching_raw() -> RawArticle:
    # What the POS has when it matches the app
    return generate_raw_article(
        name=EXPECTED.name,
        full_price=float(EXPECTED.price),
        category_id=EXPECTED.category_id,
        taxes=[EXPECTED.tax_id],
    )


def test_matches() -> None:
    assert EXPECTED.matches(matching_raw())


def test_matches_the_same_price_written_differently() -> None:
    # The POS returns 30.0 for 30.00
    raw = matching_raw().model_copy(update={"full_price": 30.0})

    assert EXPECTED.matches(raw)


# One line per change made by hand in the POS → the field it shows in
@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"name": "Whisky Y"}, PosField.NAME),
        ({"full_price": 31.5}, PosField.PRICE),
        ({"full_price": None}, PosField.PRICE),
        ({"category_id": "category-2"}, PosField.CATEGORY),
        ({"taxes": ["tax-2"]}, PosField.TAX),
    ],
)
def test_differences(change: dict[str, object], field: PosField) -> None:
    raw = matching_raw().model_copy(update=change)

    assert EXPECTED.differences(raw) == [field]
    assert not EXPECTED.matches(raw)


def test_differences_lists_every_field_changed() -> None:
    raw = matching_raw().model_copy(update={"name": "Whisky Y", "full_price": 31.5})

    assert EXPECTED.differences(raw) == [PosField.NAME, PosField.PRICE]


def test_no_differences() -> None:
    assert EXPECTED.differences(matching_raw()) == []


# One line per case: status before, does the POS match the app → status after
@pytest.mark.parametrize(
    ("status", "pos_matches", "expected_status"),
    [
        (SyncStatus.SYNCED, True, SyncStatus.SYNCED),
        (SyncStatus.SYNCED, False, SyncStatus.DRIFTED),
        (SyncStatus.DRIFTED, False, SyncStatus.DRIFTED),
        (SyncStatus.DRIFTED, True, SyncStatus.SYNCED),
        (SyncStatus.OUT_OF_SYNC, False, SyncStatus.OUT_OF_SYNC),
        (SyncStatus.OUT_OF_SYNC, True, SyncStatus.OUT_OF_SYNC),
    ],
)
def test_apply_pos_raw(
    status: SyncStatus,
    pos_matches: bool,
    expected_status: SyncStatus,
) -> None:
    pos_article = PosArticle(
        price=PRICE,
        status=status,
        raw=matching_raw(),
    )
    raw = matching_raw()
    if not pos_matches:
        raw = raw.model_copy(update={"name": "Changed in the POS"})

    pos_article.apply_pos_raw(raw=raw, expected=EXPECTED)

    assert pos_article.status == expected_status
    assert pos_article.raw == raw


def test_apply_pos_raw_without_change() -> None:
    raw = matching_raw()
    pos_article = PosArticle(
        price=PRICE,
        status=SyncStatus.SYNCED,
        raw=raw,
    )

    changed = pos_article.apply_pos_raw(raw=raw, expected=EXPECTED)

    assert not changed


def test_apply_pos_raw_only_the_status_changes() -> None:
    # Same copy as before, but it differs from the app: only the status changes
    raw = matching_raw().model_copy(update={"name": "Changed in the POS"})
    pos_article = PosArticle(
        price=PRICE,
        status=SyncStatus.SYNCED,
        raw=raw,
    )

    changed = pos_article.apply_pos_raw(raw=raw, expected=EXPECTED)

    assert changed
    assert pos_article.status == SyncStatus.DRIFTED


def test_apply_pos_raw_without_expected_values() -> None:
    # Category or tax unknown in this POS: the copy is stored, the status kept
    pos_article = PosArticle(
        price=PRICE,
        status=SyncStatus.SYNCED,
        raw=matching_raw(),
    )
    raw = matching_raw().model_copy(update={"name": "Changed in the POS"})

    changed = pos_article.apply_pos_raw(raw=raw, expected=None)

    assert changed
    assert pos_article.raw == raw
    assert pos_article.status == SyncStatus.SYNCED
