from cleanstack import EntityId
from fastapi import APIRouter, Depends, status

from app.api.dependencies.app import QueryDomain
from app.api.dependencies.user import get_current_user_id
from app.domain.labels.entities import (
    LabelBatch,
    LabelBatchInput,
    LabelBatchResult,
)
from app.domain.labels.use_cases import (
    create_label_batch,
    get_label_batch,
    get_label_batches,
)

router = APIRouter(
    prefix="/label-batches",
    tags=["Label Batches"],
    dependencies=[Depends(get_current_user_id)],
)


@router.get("", summary="Get label batches")
async def get_label_batches_endpoint(
    domain: QueryDomain,
) -> list[LabelBatch]:
    return await domain.run(get_label_batches)


@router.get("/{batch_id}", summary="Get label batch")
async def get_label_batch_endpoint(
    domain: QueryDomain,
    batch_id: EntityId,
) -> LabelBatch:
    return await domain.run(get_label_batch, batch_id=batch_id)


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create label batch")
async def create_label_batch_endpoint(
    domain: QueryDomain,
    data: LabelBatchInput,
) -> LabelBatchResult:
    return await domain.run(create_label_batch, data=data)
