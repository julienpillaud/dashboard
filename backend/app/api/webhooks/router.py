import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status

from app.api.dependencies.app import QueryDomain
from app.api.webhooks.dtos import WizishopWebhook
from app.core.logger import logger
from app.domain.stores.entities import Store
from app.domain.stores.use_cases import get_stores

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


async def get_webhook_store(
    domain: QueryDomain,
    wizishop_webhook_secret: Annotated[str, Header()] = "",
) -> Store:
    for store in await domain.run(get_stores):
        if store.online_shop is None or not store.online_shop.webhook_secret:
            continue

        if secrets.compare_digest(
            store.online_shop.webhook_secret.encode(),
            wizishop_webhook_secret.encode(),
        ):
            return store

    logger.warning("Wizishop webhook refused: unknown secret")
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid webhook secret",
    )


@router.post(
    "/wizishop",
    summary="Receive an event of a Wizishop shop",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def receive_wizishop_webhook(
    store: Annotated[Store, Depends(get_webhook_store)],
    webhook: WizishopWebhook,
) -> None:
    event = webhook.event
    order = event.data.new
    if order is None:
        logger.info(f"Wizishop webhook of store {store.name}: {event.op}, no order")
        return

    old_status = event.data.old.status_code if event.data.old else None
    skus_count = sum(len(shipping.skus) for shipping in order.content.shippings)
    logger.info(
        f"Wizishop webhook of store {store.name}: {event.op}"
        f" order {order.content.public_id} (id {order.id}),"
        f" status {old_status} -> {order.status_code}, {skus_count} skus"
    )
