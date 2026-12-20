"""The article, as the app stores it (the source of truth)."""

import datetime
from enum import StrEnum
from typing import Annotated

from cleanstack import BaseEntity, EntityId
from pydantic import BaseModel, Field, PositiveFloat, PositiveInt

from app.domain.articles.entities.online import OnlineArticle
from app.domain.articles.entities.pos import (
    PosAction,
    POSAPIResult,
    PosArticle,
    PosTask,
    RawArticle,
)
from app.domain.entities import DateTime, DecimalType

# Most articles the app handles: read in one go from the POS and the database
MAX_ARTICLES = 3000


class ArticleStatus(StrEnum):
    VISIBLE = "visible"
    HIDDEN = "hidden"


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


class StoreArticle(BaseModel):
    pos: PosArticle
    online_shop: OnlineArticle | None = None


class Article(BaseEntity):
    name: str
    category: str
    total_cost: Annotated[DecimalType, Field(gt=0, decimal_places=4)]
    tax_rate: float
    distributor: str | None
    details: ArticleDetails
    status: ArticleStatus
    store_mapping: dict[str, StoreArticle] = Field(default_factory=dict)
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
                pos_article = PosArticle.from_result(
                    price=task.price,
                    result=result,
                )
                # Created again (failed or deleted before): the rest of the store kept
                if store_id in self.store_mapping:
                    self.store_mapping[store_id].pos = pos_article
                else:
                    self.store_mapping[store_id] = StoreArticle(pos=pos_article)

            # Update: SYNCED, or OUT_OF_SYNC (new price kept, the POS has the old one)
            case PosAction.UPDATE:
                self.store_mapping[store_id].pos.apply_update(
                    price=task.price,
                    result=result,
                )

            # Never planned (plan_pos_tasks leaves these stores out)
            case PosAction.NONE:
                raise ValueError("Nothing was done in the POS")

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
