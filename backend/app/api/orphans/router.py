from cleanstack import EntityId
from fastapi import APIRouter, Depends, status

from app.api.dependencies.app import QueryDomain
from app.api.dependencies.user import get_current_user_id
from app.domain.orphans.entities import OrphanArticle
from app.domain.orphans.use_cases import delete_orphan, get_orphans

router = APIRouter(
    prefix="/orphans",
    tags=["Orphans"],
    dependencies=[Depends(get_current_user_id)],
)


@router.get("", summary="Get orphan articles")
async def get_orphans_endpoint(domain: QueryDomain) -> list[OrphanArticle]:
    return await domain.run(get_orphans)


@router.delete(
    "/{orphan_id}",
    summary="Delete an orphan article from the POS",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_orphan_endpoint(domain: QueryDomain, orphan_id: EntityId) -> None:
    await domain.run(delete_orphan, orphan_id=orphan_id)
