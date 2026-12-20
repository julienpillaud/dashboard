from cleanstack import EntityId

from app.domain.context import ContextProtocol
from app.domain.exceptions import NotFoundError, ServiceUnavailableError
from app.domain.orphans.entities import OrphanArticle
from app.domain.protocols import POSError


async def get_orphans(context: ContextProtocol) -> list[OrphanArticle]:
    return await context.orphan_repository.get_all()


async def delete_orphan(
    context: ContextProtocol,
    /,
    orphan_id: EntityId,
) -> None:
    orphan = await context.orphan_repository.get_by_id(orphan_id)
    if not orphan:
        raise NotFoundError(f"Orphan '{orphan_id}' not found")

    store = await context.store_repository.get_by_id(orphan.store_id)
    if not store:
        raise NotFoundError(f"Store '{orphan.store_id}' not found")

    try:
        manager = await context.get_pos_manager(store=store)
        await manager.delete_article(article_id=orphan.pos_id)
    except POSError as error:
        raise ServiceUnavailableError(
            f"Failed to delete article in store {store.name}: {error}"
        ) from error

    await context.orphan_repository.delete(orphan)
