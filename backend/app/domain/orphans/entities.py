from cleanstack import BaseEntity, EntityId

from app.domain.entities import DateTime, DecimalType


class OrphanArticle(BaseEntity):
    store_id: EntityId
    store_name: str
    pos_id: str
    name: str
    category: str
    price: DecimalType | None  # None: no price in the POS
    stock_quantity: int | None
    barcode: str | None
    created_at: DateTime
