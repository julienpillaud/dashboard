from typing import Any

from pydantic import BaseModel


class WebhookShipping(BaseModel):
    skus: list[Any]


class WebhookOrderContent(BaseModel):
    public_id: str
    shippings: list[WebhookShipping]


class WebhookOrder(BaseModel):
    id: int
    status_code: int
    content: WebhookOrderContent


class WebhookPreviousOrder(BaseModel):
    status_code: int


class WebhookData(BaseModel):
    old: WebhookPreviousOrder | None
    new: WebhookOrder | None


class WebhookEvent(BaseModel):
    op: str
    data: WebhookData


class WizishopWebhook(BaseModel):
    type: str
    event: WebhookEvent
