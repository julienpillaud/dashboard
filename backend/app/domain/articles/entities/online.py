from typing import NamedTuple

from pydantic import BaseModel

from app.domain.articles.entities.sync import SyncStatus


class RawOnlineArticle(BaseModel):
    id: str
    sku: str
    label: str
    stock: int | None
    status: str


class OnlineArticle(BaseModel):
    status: SyncStatus
    # The last copy of the article received from the online shop
    raw: RawOnlineArticle | None = None


class OnlineStock(NamedTuple):
    """A stock to send to the online shop."""

    sku: str
    stock: int
    # For the logs: the article and the stock the online shop had
    name: str
    previous_stock: int | None
