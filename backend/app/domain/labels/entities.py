from enum import StrEnum
from typing import Annotated

from cleanstack import BaseEntity, EntityId
from pydantic import BaseModel, Field, PositiveInt

from app.domain.articles.entities import (
    Article,
    ArticleDetails,
)
from app.domain.categories.entities import LabelFormat
from app.domain.entities import DateTime, DecimalType


class LabelExclusionReason(StrEnum):
    ARTICLE_NOT_FOUND = "article_not_found"
    CATEGORY_NOT_FOUND = "category_not_found"


class Label(BaseModel):
    article_id: EntityId
    name: str
    price: Annotated[DecimalType, Field(gt=0, decimal_places=2)]
    details: ArticleDetails


class LabelSheet(BaseModel):
    label_format: LabelFormat
    labels: list[Label]


class LabelBatch(BaseEntity):
    store_id: EntityId
    store_name: str
    created_at: DateTime
    sheets: list[LabelSheet]


class LabelExclusion(BaseModel):
    article_id: EntityId
    article_name: str | None
    reason: LabelExclusionReason


class LabelBatchResult(BaseModel):
    batch: LabelBatch
    excluded: list[LabelExclusion]


class ArticleQuantity(BaseModel):
    article_id: EntityId
    quantity: PositiveInt


class LabelBatchInput(BaseModel):
    store_id: EntityId
    items: list[ArticleQuantity]


class ResolvedArticle(BaseModel):
    article: Article
    quantity: PositiveInt
    label_format: LabelFormat
