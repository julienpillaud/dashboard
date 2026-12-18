"""The article in the POS of each store: its copy, status and the POS results."""

from decimal import Decimal
from enum import StrEnum
from typing import Annotated, NamedTuple

from pydantic import BaseModel, Field

from app.domain.entities import BaseRawEntity, DecimalType
from app.domain.stores.entities import Store


class RawArticle(BaseRawEntity):
    category_id: str
    taxes: list[str]
    icon_text: str
    color: str
    barcode: str | None
    in_stock: bool
    reference: str | None
    full_price: float | None
    stock_quantity: int | None


class POSStatus(StrEnum):
    SYNCED = "synced"
    OUT_OF_SYNC = "out_of_sync"
    NOT_CREATED = "not_created"
    # Changed by hand in the POS: it no longer has the values of the app
    DRIFTED = "drifted"
    # Deleted by hand in the POS: it no longer has the article
    DELETED = "deleted"


class PosAction(StrEnum):
    """What to do in the POS of a store to make it match the app."""

    CREATE = "create"
    UPDATE = "update"
    NONE = "none"


class PosTask(NamedTuple):
    """One thing to do in the POS of one store, at a given price."""

    store: Store
    action: PosAction
    price: Decimal


class PosField(StrEnum):
    """A value the app sends to the POS, that can be changed there by hand."""

    NAME = "name"
    PRICE = "price"
    CATEGORY = "category"
    TAX = "tax"


class POSResultStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"


class POSAPIResult[T](BaseModel):
    status: POSResultStatus
    data: T | None


class ArticleSynchronizationResult(BaseModel):
    updated: int
    failed_stores: list[str]


class PosValues(NamedTuple):
    """What the POS of one store should have for an article."""

    name: str
    price: Decimal
    category_id: str  # Tactill id of the category in this store
    tax_id: str  # Tactill id of the tax in this store

    def differences(self, raw: RawArticle) -> list[PosField]:
        """The fields where the raw received from the POS differs from these values."""
        differences = []
        if raw.name != self.name:
            differences.append(PosField.NAME)
        if not self._same_price(raw.full_price):
            differences.append(PosField.PRICE)
        if raw.category_id != self.category_id:
            differences.append(PosField.CATEGORY)
        if raw.taxes != [self.tax_id]:
            differences.append(PosField.TAX)

        return differences

    def matches(self, raw: RawArticle) -> bool:
        """True if the raw received from the POS has these values."""
        return not self.differences(raw)

    def _same_price(self, raw_price: float | None) -> bool:
        if raw_price is None:
            return False

        # The POS returns the price as a float (30.0 for 30.00): Decimal compares
        # the values, so 30.0 equals 30.00
        return Decimal(str(raw_price)) == self.price


class PosDifference(BaseModel):
    """A field changed by hand in the POS, with both values, ready to display."""

    field: PosField
    app: str
    pos: str | None  # None: empty in the POS, or a category or tax unknown to the app


class StorePosDifferences(BaseModel):
    """The fields changed by hand in the POS of one store."""

    store_id: str
    store_name: str
    differences: list[PosDifference]


class PosSnapshot(NamedTuple):
    """The articles of the POS of every store, as just read."""

    raws_by_store: dict[str, dict[str, RawArticle]]  # store id, then POS id
    failed_stores: list[str]  # slugs of the stores whose POS did not answer

    def has_answered(self, store_id: str) -> bool:
        """True if the POS of this store answered: its articles are known."""
        return store_id in self.raws_by_store

    def find(self, store_id: str, pos_id: str) -> RawArticle | None:
        """The raw of an article in a store.

        None if the POS of this store did not answer, or does not have it
        (deleted in the POS).
        """
        store_raws = self.raws_by_store.get(store_id)
        if store_raws is None:
            return None

        return store_raws.get(pos_id)


class PosArticle(BaseModel):
    """The article in the POS of one store."""

    store_name: str
    # The price wanted by the app (the source of truth), even if the POS failed
    price: Annotated[DecimalType, Field(gt=0, decimal_places=2)]
    status: POSStatus
    # The last copy of the article received from the POS: what the POS has
    raw: RawArticle | None

    @classmethod
    def from_result(
        cls,
        store: Store,
        price: Decimal,
        result: POSAPIResult[RawArticle],
    ) -> PosArticle:
        status = (
            POSStatus.SYNCED
            if result.status == POSResultStatus.SUCCESS
            else POSStatus.NOT_CREATED
        )
        return cls(
            store_name=store.name,
            price=price,
            status=status,
            raw=result.data,
        )

    def apply_update(self, price: Decimal, result: POSAPIResult[RawArticle]) -> None:
        # The app keeps the new price either way: it is the source of truth
        self.price = price
        match result.status:
            # The POS has the new values
            case POSResultStatus.SUCCESS:
                self.status = POSStatus.SYNCED
                self.raw = result.data
            # The POS still has the old values (raw): to send again
            case POSResultStatus.FAILED:
                self.status = POSStatus.OUT_OF_SYNC

    def apply_pos_raw(self, raw: RawArticle, expected: PosValues | None) -> bool:
        """Store the raw of the article just received from the POS.

        expected: what the POS of this store should have, from the app.
            None when it cannot be known: the status is then left as it is
        Returns True if the raw or the status changed (the article must be saved).
        """
        old_raw = self.raw
        old_status = self.status

        self.raw = raw
        if expected is not None:
            self.status = self._status_after_raw(raw=raw, expected=expected)

        return self.raw != old_raw or self.status != old_status

    def apply_pos_deletion(self) -> None:
        """The POS no longer has the article: it was deleted there by hand."""
        self.status = POSStatus.DELETED
        self.raw = None

    def _status_after_raw(self, raw: RawArticle, expected: PosValues) -> POSStatus:
        match self.status:
            # Up to date or drifted: the raw tells if the POS still has the
            # values of the app (a drift can be undone by hand in the POS)
            case POSStatus.SYNCED | POSStatus.DRIFTED:
                if expected.matches(raw):
                    return POSStatus.SYNCED
                return POSStatus.DRIFTED

            # A known issue (creation or last update failed): left as it is,
            # fixing it sends the values of the app, which fixes a drift too
            case POSStatus.NOT_CREATED | POSStatus.OUT_OF_SYNC | POSStatus.DELETED:
                return self.status

    def required_action(self, price: Decimal, has_pos_changes: bool) -> PosAction:
        """What to do in the POS of this store so that it matches the app.

        price: the price wanted for this store (new one, or the current one)
        has_pos_changes: True if a field sent to the POS (name, category, tax)
            changed in the app
        """
        match self.status:
            # The article does not exist in the POS: its creation failed, or
            # it was deleted there by hand. Create it, whatever changed (the
            # creation sends every field)
            case POSStatus.NOT_CREATED | POSStatus.DELETED:
                return PosAction.CREATE

            # The article exists, but the POS has old values: the last update
            # failed. Send it again, even if nothing changed since
            case POSStatus.OUT_OF_SYNC:
                return PosAction.UPDATE

            # The POS is up to date, but the app changed a field it holds
            # (name, category, tax or price): send the new values
            case POSStatus.SYNCED if has_pos_changes or price != self.price:
                return PosAction.UPDATE

            # The POS is up to date and nothing it holds changed: nothing to do
            # (e.g. only the distributor or the details changed)
            case POSStatus.SYNCED:
                return PosAction.NONE

            # Changed by hand in the POS: send the values of the app again
            case POSStatus.DRIFTED:
                return PosAction.UPDATE
