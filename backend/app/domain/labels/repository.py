from typing import Protocol

from cleanstack import EntityId

from app.domain.labels.entities import LabelBatch


class LabelBatchRepositoryProtocol(Protocol):
    async def get_all(self) -> list[LabelBatch]: ...

    async def get_by_id(self, entity_id: EntityId, /) -> LabelBatch | None: ...

    async def save(self, entity: LabelBatch, /) -> None: ...
