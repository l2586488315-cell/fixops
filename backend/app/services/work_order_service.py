from datetime import datetime
import secrets

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.device import Device
from app.models.user import User
from app.models.work_order import OperationLog, WorkOrder, WorkOrderLog
from app.schemas.work_order import WorkOrderCreate, WorkOrderUpdate


ADMIN_ROLE = "ADMIN"
REPAIR_ROLE = "REPAIR"
ACTIVE_STATUSES = ("PENDING", "ASSIGNED", "PROCESSING")
VALID_TRANSITIONS = {
    "PENDING": {"ASSIGNED"},
    "ASSIGNED": {"PROCESSING"},
    "PROCESSING": {"COMPLETED"},
    "COMPLETED": set(),
}


class WorkOrderBusinessError(ValueError):
    """工单状态或关联数据不满足业务规则。"""


class WorkOrderPermissionError(PermissionError):
    """当前用户无权执行工单操作。"""


def normalized_role(user: User) -> str:
    return (user.role or "").upper()


def can_view_work_order(user: User, work_order: WorkOrder) -> bool:
    role = normalized_role(user)
    if role == ADMIN_ROLE:
        return True
    if role == REPAIR_ROLE:
        return work_order.assignee_id == user.id
    return work_order.reporter_id == user.id


def can_edit_work_order(user: User, work_order: WorkOrder) -> bool:
    if normalized_role(user) == ADMIN_ROLE:
        return True
    return work_order.reporter_id == user.id and work_order.status == "PENDING"


def _visible_condition(user: User):
    role = normalized_role(user)
    if role == ADMIN_ROLE:
        return None
    if role == REPAIR_ROLE:
        return WorkOrder.assignee_id == user.id
    return WorkOrder.reporter_id == user.id


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _generate_order_no() -> str:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"WO{timestamp}{secrets.token_hex(4).upper()}"


def _record_operation(
    db: AsyncSession,
    work_order: WorkOrder,
    operator: User,
    action: str,
    content: str,
) -> None:
    db.add(
        WorkOrderLog(
            work_order_id=work_order.id,
            operator_id=operator.id,
            action=action,
            content=content,
        )
    )
    db.add(
        OperationLog(
            user_id=operator.id,
            module="work_order",
            action=action,
            target_id=work_order.id,
            detail=content,
        )
    )


async def _refresh_timestamps(db: AsyncSession, work_order: WorkOrder) -> None:
    """只刷新数据库生成的时间列，保留已加载的关联对象供响应序列化。"""
    await db.refresh(
        work_order,
        attribute_names=["created_at", "updated_at", "completed_at"],
    )


async def _commit(db: AsyncSession) -> None:
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise


async def get_work_order_by_id(
    db: AsyncSession,
    work_order_id: int,
    *,
    for_update: bool = False,
) -> WorkOrder | None:
    query = (
        select(WorkOrder)
        .options(
            selectinload(WorkOrder.device),
            selectinload(WorkOrder.reporter),
            selectinload(WorkOrder.assignee),
        )
        .where(WorkOrder.id == work_order_id)
    )
    if for_update:
        query = query.with_for_update()
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def list_work_orders(
    db: AsyncSession,
    current_user: User,
    *,
    skip: int = 0,
    limit: int = 20,
    status: str | None = None,
    priority: str | None = None,
    device_id: int | None = None,
    assignee_id: int | None = None,
    keyword: str | None = None,
) -> tuple[list[WorkOrder], int]:
    filters = []
    visible = _visible_condition(current_user)
    if visible is not None:
        filters.append(visible)
    if status:
        filters.append(WorkOrder.status == status)
    if priority:
        filters.append(WorkOrder.priority == priority)
    if device_id is not None:
        filters.append(WorkOrder.device_id == device_id)
    if assignee_id is not None:
        filters.append(WorkOrder.assignee_id == assignee_id)
    if keyword and keyword.strip():
        pattern = f"%{_escape_like(keyword.strip())}%"
        filters.append(
            or_(
                WorkOrder.order_no.like(pattern, escape="\\"),
                WorkOrder.title.like(pattern, escape="\\"),
                WorkOrder.description.like(pattern, escape="\\"),
                WorkOrder.device.has(
                    or_(
                        Device.name.like(pattern, escape="\\"),
                        Device.device_no.like(pattern, escape="\\"),
                    )
                ),
            )
        )

    count_query = select(func.count(WorkOrder.id))
    if filters:
        count_query = count_query.where(*filters)
    total = int((await db.execute(count_query)).scalar_one())

    query = (
        select(WorkOrder)
        .options(
            selectinload(WorkOrder.device),
            selectinload(WorkOrder.reporter),
            selectinload(WorkOrder.assignee),
        )
        .where(*filters)
        .order_by(WorkOrder.created_at.desc(), WorkOrder.id.desc())
        .offset(skip)
        .limit(limit)
    )
    items = list((await db.execute(query)).scalars().all())
    return items, total


async def create_work_order(
    db: AsyncSession,
    data: WorkOrderCreate,
    reporter: User,
) -> WorkOrder:
    result = await db.execute(
        select(Device).where(Device.id == data.device_id).with_for_update()
    )
    device = result.scalar_one_or_none()
    if device is None:
        raise WorkOrderBusinessError("设备不存在")
    if device.status == "DISABLED":
        raise WorkOrderBusinessError("停用设备不能创建维修工单")

    work_order = WorkOrder(
        order_no=_generate_order_no(),
        device_id=device.id,
        reporter_id=reporter.id,
        title=data.title,
        description=data.description,
        priority=data.priority,
        status="PENDING",
        device=device,
        reporter=reporter,
    )
    db.add(work_order)
    await db.flush()
    # 设备正在维修时保留“维修保养”，避免新报修把更具体的状态覆盖掉。
    if device.status != "MAINTENANCE":
        device.status = "FAULT"
    _record_operation(
        db,
        work_order,
        reporter,
        "CREATE",
        f"创建设备维修工单，优先级：{data.priority}",
    )
    await _commit(db)
    await _refresh_timestamps(db, work_order)
    return work_order


async def update_work_order(
    db: AsyncSession,
    work_order: WorkOrder,
    data: WorkOrderUpdate,
    operator: User,
) -> WorkOrder:
    if work_order.status == "COMPLETED":
        raise WorkOrderBusinessError("已完成工单不能修改")
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        return work_order

    changed_fields = []
    labels = {"title": "标题", "description": "故障描述", "priority": "优先级"}
    for field, value in changes.items():
        setattr(work_order, field, value)
        changed_fields.append(labels[field])
    _record_operation(
        db,
        work_order,
        operator,
        "UPDATE",
        f"修改工单信息：{'、'.join(changed_fields)}",
    )
    await _commit(db)
    await _refresh_timestamps(db, work_order)
    return work_order


async def assign_work_order(
    db: AsyncSession,
    work_order: WorkOrder,
    assignee_id: int,
    operator: User,
    remark: str | None = None,
) -> WorkOrder:
    if normalized_role(operator) != ADMIN_ROLE:
        raise WorkOrderPermissionError("只有管理员可以分配工单")
    if work_order.status not in {"PENDING", "ASSIGNED"}:
        raise WorkOrderBusinessError("当前状态不能分配维修人员")

    result = await db.execute(select(User).where(User.id == assignee_id, User.status == 1))
    assignee = result.scalar_one_or_none()
    if assignee is None or normalized_role(assignee) not in {REPAIR_ROLE, ADMIN_ROLE}:
        raise WorkOrderBusinessError("维修人员不存在、已禁用或角色不符合要求")

    work_order.assignee_id = assignee.id
    work_order.assignee = assignee
    work_order.status = "ASSIGNED"
    content = f"分配给维修人员：{assignee.real_name}"
    if remark and remark.strip():
        content += f"；说明：{remark.strip()}"
    _record_operation(db, work_order, operator, "ASSIGN", content)
    await _commit(db)
    await _refresh_timestamps(db, work_order)
    return work_order


async def process_work_order(
    db: AsyncSession,
    work_order: WorkOrder,
    operator: User,
    content: str | None = None,
) -> WorkOrder:
    if work_order.assignee_id != operator.id:
        raise WorkOrderPermissionError("只有被分配的维修人员可以开始处理工单")
    if work_order.status != "ASSIGNED":
        raise WorkOrderBusinessError("只有已分配的工单可以开始处理")

    work_order.status = "PROCESSING"
    work_order.device.status = "MAINTENANCE"
    log_content = content.strip() if content and content.strip() else "维修人员开始处理工单"
    _record_operation(db, work_order, operator, "START", log_content)
    await _commit(db)
    await _refresh_timestamps(db, work_order)
    return work_order


async def complete_work_order(
    db: AsyncSession,
    work_order: WorkOrder,
    operator: User,
    content: str | None = None,
) -> WorkOrder:
    if work_order.assignee_id != operator.id:
        raise WorkOrderPermissionError("只有被分配的维修人员可以完成工单")
    if work_order.status != "PROCESSING":
        raise WorkOrderBusinessError("只有处理中的工单可以完成")

    work_order.status = "COMPLETED"
    work_order.completed_at = datetime.now().replace(microsecond=0)
    log_content = content.strip() if content and content.strip() else "维修完成，工单已关闭"
    _record_operation(db, work_order, operator, "COMPLETE", log_content)

    result = await db.execute(
        select(WorkOrder.status).where(
            WorkOrder.device_id == work_order.device_id,
            WorkOrder.id != work_order.id,
            WorkOrder.status.in_(ACTIVE_STATUSES),
        )
    )
    remaining_statuses = set(result.scalars().all())
    if "PROCESSING" in remaining_statuses:
        work_order.device.status = "MAINTENANCE"
    elif remaining_statuses:
        work_order.device.status = "FAULT"
    else:
        work_order.device.status = "NORMAL"

    await _commit(db)
    await _refresh_timestamps(db, work_order)
    return work_order


async def list_work_order_logs(
    db: AsyncSession, work_order_id: int
) -> list[WorkOrderLog]:
    query = (
        select(WorkOrderLog)
        .options(selectinload(WorkOrderLog.operator))
        .where(WorkOrderLog.work_order_id == work_order_id)
        .order_by(WorkOrderLog.created_at.asc(), WorkOrderLog.id.asc())
    )
    result = await db.execute(query)
    return list(result.scalars().all())


async def list_assignable_users(db: AsyncSession) -> list[User]:
    query = (
        select(User)
        .where(
            User.status == 1,
            func.upper(User.role).in_((REPAIR_ROLE, ADMIN_ROLE)),
        )
        .order_by(User.real_name.asc(), User.id.asc())
    )
    result = await db.execute(query)
    return list(result.scalars().all())
