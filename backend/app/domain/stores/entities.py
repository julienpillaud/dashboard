from cleanstack import BaseEntity
from pydantic import BaseModel


class PosSettings(BaseModel):
    api_key: str


class OnlineShopSettings(BaseModel):
    username: str
    password: str
    webhook_secret: str | None = None


class Store(BaseEntity):
    name: str
    slug: str
    pos: PosSettings
    online_shop: OnlineShopSettings | None = None
