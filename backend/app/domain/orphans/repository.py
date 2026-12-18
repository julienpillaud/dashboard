from typing import Protocol

from cleanstack import EntityId

from app.domain.orphans.entities import OrphanArticle


class OrphanRepositoryProtocol(Protocol):
    async def get_all(self) -> list[OrphanArticle]: ...

    async def get_by_id(self, entity_id: EntityId, /) -> OrphanArticle | None: ...

    async def get_store_orphans(self, store_id: EntityId) -> list[OrphanArticle]: ...

    async def delete(self, entity: OrphanArticle, /) -> None: ...

    async def replace_store_orphans(
        self,
        store_id: EntityId,
        orphans: list[OrphanArticle],
    ) -> None: ...
