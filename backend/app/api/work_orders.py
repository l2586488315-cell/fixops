from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.models.work_order import WorkOrder
from app.schemas.work_order import (
    WorkOrderAction,
    WorkOrderAssign,
    WorkOrderCreate,
    WorkOrderListResponse,
    WorkOrderLogResponse,
    WorkOrderResponse,
    WorkOrderTransition,
    WorkOrderUpdate,
    WorkOrderUserBrief,
)
from app.services import work_order_service as service


router = APIRouter(prefix="/work-orders", tags=["工单管理"])


async def _get_order(
    db: AsyncSession,
    work_order_id: int,
    current_user: User,
    *,
    for_update: bool = False,
) -> WorkOrder:
    work_order = await service.get_work_order_by_id(
        db, work_order_id, for_update=for_update
    )
    if work_order is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    if not service.can_view_work_order(current_user, work_order):
        raise HTTPException(status_code=403, detail="无权访问该工单")
    return work_order


def _business_error(error: Exception) -> HTTPException:
    return HTTPException(status_code=409, detail=str(error))


@router.post("/", response_model=WorkOrderResponse, status_code=201)
async def create_work_order_api(
    data: WorkOrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return await service.create_work_order(db, data, current_user)
    except service.WorkOrderBusinessError as error:
        raise _business_error(error)
    except IntegrityError:
        raise HTTPException(status_code=409, detail="工单编号冲突，请重试")


@router.get("/", response_model=WorkOrderListResponse)
async def list_work_orders_api(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(
        default=None, pattern="^(PENDING|ASSIGNED|PROCESSING|COMPLETED)$"
    ),
    priority: str | None = Query(
        default=None, pattern="^(LOW|MEDIUM|HIGH|URGENT)$"
    ),
    device_id: int | None = Query(default=None, gt=0),
    assignee_id: int | None = Query(default=None, gt=0),
    keyword: str | None = Query(default=None, max_length=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = await service.list_work_orders(
        db,
        current_user,
        skip=skip,
        limit=limit,
        status=status,
        priority=priority,
        device_id=device_id,
        assignee_id=assignee_id,
        keyword=keyword,
    )
    return {"items": items, "total": total, "skip": skip, "limit": limit}


@router.get("/assignees", response_model=list[WorkOrderUserBrief])
async def list_assignees_api(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if service.normalized_role(current_user) != service.ADMIN_ROLE:
        raise HTTPException(status_code=403, detail="只有管理员可以查看可分配人员")
    return await service.list_assignable_users(db)


@router.get("/{work_order_id}", response_model=WorkOrderResponse)
async def get_work_order_api(
    work_order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await _get_order(db, work_order_id, current_user)


@router.patch("/{work_order_id}", response_model=WorkOrderResponse)
async def update_work_order_api(
    work_order_id: int,
    data: WorkOrderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    work_order = await _get_order(
        db, work_order_id, current_user, for_update=True
    )
    if not service.can_edit_work_order(current_user, work_order):
        raise HTTPException(status_code=403, detail="无权修改该工单")
    try:
        return await service.update_work_order(db, work_order, data, current_user)
    except service.WorkOrderBusinessError as error:
        raise _business_error(error)


@router.post("/{work_order_id}/assign", response_model=WorkOrderResponse)
async def assign_work_order_api(
    work_order_id: int,
    data: WorkOrderAssign,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    work_order = await _get_order(
        db, work_order_id, current_user, for_update=True
    )
    try:
        return await service.assign_work_order(
            db, work_order, data.assignee_id, current_user, data.remark
        )
    except service.WorkOrderPermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except service.WorkOrderBusinessError as error:
        raise _business_error(error)


@router.post("/{work_order_id}/process", response_model=WorkOrderResponse)
async def process_work_order_api(
    work_order_id: int,
    data: WorkOrderAction,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    work_order = await _get_order(
        db, work_order_id, current_user, for_update=True
    )
    try:
        return await service.process_work_order(
            db, work_order, current_user, data.content
        )
    except service.WorkOrderPermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except service.WorkOrderBusinessError as error:
        raise _business_error(error)


@router.post("/{work_order_id}/complete", response_model=WorkOrderResponse)
async def complete_work_order_api(
    work_order_id: int,
    data: WorkOrderAction,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    work_order = await _get_order(
        db, work_order_id, current_user, for_update=True
    )
    try:
        return await service.complete_work_order(
            db, work_order, current_user, data.content
        )
    except service.WorkOrderPermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except service.WorkOrderBusinessError as error:
        raise _business_error(error)


@router.post("/{work_order_id}/transition", response_model=WorkOrderResponse)
async def transition_work_order_api(
    work_order_id: int,
    data: WorkOrderTransition,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    work_order = await _get_order(
        db, work_order_id, current_user, for_update=True
    )
    if data.target_status not in service.VALID_TRANSITIONS.get(work_order.status, set()):
        raise HTTPException(
            status_code=409,
            detail=f"工单不能从 {work_order.status} 流转到 {data.target_status}",
        )
    try:
        if data.target_status == "ASSIGNED":
            if data.assignee_id is None:
                raise HTTPException(status_code=422, detail="分配工单时必须指定维修人员")
            return await service.assign_work_order(
                db, work_order, data.assignee_id, current_user, data.content
            )
        if data.target_status == "PROCESSING":
            return await service.process_work_order(
                db, work_order, current_user, data.content
            )
        return await service.complete_work_order(
            db, work_order, current_user, data.content
        )
    except service.WorkOrderPermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))
    except service.WorkOrderBusinessError as error:
        raise _business_error(error)


@router.get("/{work_order_id}/logs", response_model=list[WorkOrderLogResponse])
async def get_work_order_logs_api(
    work_order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _get_order(db, work_order_id, current_user)
    return await service.list_work_order_logs(db, work_order_id)
