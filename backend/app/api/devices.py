
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceResponse
from app.services.device_service import (
    create_device,
    get_device_by_id,
    get_devices,
    update_device,
    delete_device
)

router = APIRouter(prefix="/devices", tags=["设备管理"])


# 新增设备
@router.post("/", response_model=DeviceResponse, status_code=201)
async def create_device_api(
    device_data: DeviceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return await create_device(db, device_data)
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="设备编号已存在"
        )


# 查询设备列表

# 查询设备列表（支持分页和状态筛选）
@router.get("/", response_model=list[DeviceResponse])
async def get_devices_api(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    status: str | None = Query(
        default=None,
        pattern="^(NORMAL|FAULT|MAINTENANCE|DISABLED)$"
    ),
    keyword: str | None = Query(default=None, max_length=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if keyword:
        return await get_devices(db, skip, limit, status, keyword)
    return await get_devices(db, skip, limit, status)



# 查询设备详情
@router.get("/{device_id}", response_model=DeviceResponse)
async def get_device_api(
    device_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    device = await get_device_by_id(db, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="设备不存在"
        )

    return device


# 修改设备
@router.put("/{device_id}", response_model=DeviceResponse)
async def update_device_api(
    device_id: int,
    device_data: DeviceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    device = await get_device_by_id(db, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="设备不存在"
        )

    try:
        return await update_device(db, device, device_data)

    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="设备信息与现有数据冲突"
        )


# 删除设备
@router.delete("/{device_id}")
async def delete_device_api(
    device_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    device = await get_device_by_id(db, device_id)

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="设备不存在"
        )

    try:
        await delete_device(db, device)
    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="设备已关联维修工单，不能删除",
        )

    return {
        "success": True,
        "message": "设备删除成功"
    }
