from cleanstack import BaseEntity, EntityId

from app.domain.entities import DecimalType


class OrphanArticle(BaseEntity):
    store_id: EntityId
    store_name: str
    pos_id: str
    name: str
    category: str
    price: DecimalType | None  # None: no price in the POS
