from typing import Protocol

from cleanstack import EntityId, FilterEntity, PaginatedResponse, Pagination, SortEntity

from app.domain.articles.entities.articles import Article


class ArticleRepositoryProtocol(Protocol):
    async def get_all(
        self,
        search: str | None = None,
        filters: list[FilterEntity] | None = None,
        sort: list[SortEntity] | None = None,
        pagination: Pagination | None = None,
    ) -> PaginatedResponse[Article]: ...

    async def get_by_ids(self, entity_ids: list[EntityId], /) -> list[Article]: ...

    async def get_by_id(self, entity_id: EntityId, /) -> Article | None: ...

    async def save(self, entity: Article) -> None: ...

    async def update(self, entity: Article) -> None: ...

    async def count(self, filters: list[FilterEntity] | None = None) -> int: ...

    async def save_many(self, entities: list[Article], /) -> None: ...

    async def update_many(self, entities: list[Article], /) -> None: ...

    async def delete_many(self, entities: list[Article], /) -> None: ...
