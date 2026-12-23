
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.schemas.device import DeviceCreate, DeviceUpdate


# 1. 新增设备
async def create_device(
    db: AsyncSession,
    device_data: DeviceCreate
):
    device = Device(**device_data.model_dump())

    try:
        db.add(device)
        await db.commit()
        await db.refresh(device)
        return device

    except Exception:
        await db.rollback()
        raise


# 2. 根据设备 ID 查询
async def get_device_by_id(
    db: AsyncSession,
    device_id: int
):
    result = await db.execute(
        select(Device).where(Device.id == device_id)
    )

    return result.scalar_one_or_none()


# 3. 查询设备列表

# 3. 查询设备列表（支持分页和状态筛选）
async def get_devices(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 20,
    status: str | None = None,
    keyword: str | None = None,
):
    query = select(Device)

    # 如果传入设备状态，则增加筛选条件
    if status is not None:
        query = query.where(Device.status == status)
    if keyword and keyword.strip():
        value = keyword.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{value}%"
        query = query.where(
            or_(
                Device.device_no.like(pattern, escape="\\"),
                Device.name.like(pattern, escape="\\"),
                Device.model.like(pattern, escape="\\"),
                Device.location.like(pattern, escape="\\"),
            )
        )

    # 按设备 ID 倒序排列，并分页
    query = (
        query
        .order_by(Device.id.desc())
        .offset(skip)
        .limit(limit)
    )

    result = await db.execute(query)

    return result.scalars().all()


# 4. 修改设备
async def update_device(
    db: AsyncSession,
    device: Device,
    device_data: DeviceUpdate
):
    update_data = device_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(device, key, value)

    try:
        await db.commit()
        await db.refresh(device)
        return device

    except Exception:
        await db.rollback()
        raise


# 5. 删除设备
async def delete_device(
    db: AsyncSession,
    device: Device
):
    try:
        await db.delete(device)
        await db.commit()
        return True

    except Exception:
        await db.rollback()
        raise
