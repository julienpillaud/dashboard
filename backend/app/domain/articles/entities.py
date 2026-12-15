import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, NamedTuple

from cleanstack import BaseEntity, EntityId
from pydantic import BaseModel, Field, PositiveFloat, PositiveInt

from app.domain.entities import BaseRawEntity, DateTime, DecimalType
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


class ArticleColor(StrEnum):
    AMBREE = "Ambrée"
    BLANCHE = "Blanche"
    BLONDE = "Blonde"
    BRUNE = "Brune"
    FRUITEE = "Fruitée"
    BLANC = "Blanc"
    ROSE = "Rosé"
    ROUGE = "Rouge"


class ArticleTaste(StrEnum):
    BOISE = "Boisé"
    EPICE = "Epicé"
    FLORAL = "Floral"
    FRUITE = "Fruité"
    IODE = "Iodé"
    TOASTE = "Toasté"
    TOURBE = "Tourbé"
    VEGETAL = "Végétal"


class VolumeUnit(StrEnum):
    CENTILITER = "cL"
    LITER = "L"


class ArticleVolume(BaseModel):
    value: PositiveFloat
    unit: VolumeUnit


class ArticleOrigin(BaseModel):
    name: str
    code: str | None = None


class ArticleDeposit(BaseModel):
    unit: Annotated[DecimalType, Field(gt=0, decimal_places=2)]
    crate: Annotated[DecimalType, Field(gt=0, decimal_places=2)] | None
    packaging: PositiveInt | None


class ArticleDetails(BaseModel):
    origin: ArticleOrigin | None
    color: ArticleColor | None
    taste: ArticleTaste | None
    volume: ArticleVolume | None
    alcohol_by_volume: float | None
    deposit: ArticleDeposit | None


class POSStatus(StrEnum):
    SYNCED = "synced"
    OUT_OF_SYNC = "out_of_sync"
    NOT_CREATED = "not_created"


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

    def synchronize(self, raw: RawArticle, /) -> None:
        self.raw = raw

    def required_action(self, price: Decimal, has_pos_changes: bool) -> PosAction:
        """What to do in the POS of this store so that it matches the app.

        price: the price wanted for this store (new one, or the current one)
        has_pos_changes: True if a field sent to the POS (name, category, tax)
            changed in the app
        """
        match self.status:
            # The article does not exist in the POS: its creation failed.
            # Create it, whatever changed (the creation sends every field)
            case POSStatus.NOT_CREATED:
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


class Article(BaseEntity):
    name: str
    category: str
    total_cost: Annotated[DecimalType, Field(gt=0, decimal_places=4)]
    tax_rate: float
    distributor: str | None
    details: ArticleDetails
    store_mapping: dict[str, PosArticle] = Field(default_factory=dict)
    created_at: DateTime
    updated_at: DateTime

    def apply_input(self, data: ArticleInput, current_time: datetime.datetime) -> None:
        """Replace the fields of the article with the input of an update.

        Prices are not set here: they are stored per store, with the result
        of the POS call (see PosArticle.apply_update).
        """
        self.name = data.name
        self.category = data.category
        self.total_cost = data.total_cost
        self.tax_rate = data.tax_rate
        self.distributor = data.distributor
        self.details = data.details
        self.updated_at = current_time

    def apply_pos_result(
        self,
        task: PosTask,
        result: POSAPIResult[RawArticle],
    ) -> None:
        """Store in the article the result of a task done in the POS."""
        store_id = str(task.store.id)
        match task.action:
            # Creation: SYNCED with the POS article, or still NOT_CREATED
            case PosAction.CREATE:
                self.store_mapping[store_id] = PosArticle.from_result(
                    store=task.store,
                    price=task.price,
                    result=result,
                )

            # Update: SYNCED, or OUT_OF_SYNC (new price kept, the POS has the old one)
            case PosAction.UPDATE:
                self.store_mapping[store_id].apply_update(
                    price=task.price,
                    result=result,
                )

            # Never planned (plan_pos_tasks leaves these stores out)
            case PosAction.NONE:
                raise ValueError("Nothing was done in the POS")

    def synchronize_store_mapping(self, raws: dict[str, RawArticle], /) -> None:
        for store_id, raw in raws.items():
            self.store_mapping[store_id].synchronize(raw)

    def has_pos_changes(self, data: ArticleInput, /) -> bool:
        # Fields sent to the POS: other fields only live in our database
        return (
            data.name != self.name
            or data.category != self.category
            or data.tax_rate != self.tax_rate
        )


class ArticleInput(BaseModel):
    name: str
    category: str
    total_cost: Annotated[DecimalType, Field(gt=0, decimal_places=4)]
    tax_rate: float
    distributor: str | None
    details: ArticleDetails
    prices: dict[EntityId, Annotated[DecimalType, Field(gt=0, decimal_places=2)]]


class POSResultStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"


class POSAPIResult[T](BaseModel):
    status: POSResultStatus
    data: T | None


class ArticleSynchronizationResult(BaseModel):
    updated: int
    failed_stores: list[str]
