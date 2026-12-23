from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.device import Device
from app.models.user import User
from app.models.work_order import OperationLog, WorkOrder, WorkOrderLog
from app.schemas.work_order import WorkOrderCreate, WorkOrderUpdate
from app.services import work_order_service as service


def make_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    db.flush = AsyncMock()
    db.add = MagicMock()
    return db


def make_user(user_id=2, role="REPAIR"):
    return User(
        id=user_id,
        username=f"user{user_id}",
        password_hash="hash",
        real_name=f"用户{user_id}",
        role=role,
        status=1,
    )


def make_device(device_id=10, status="NORMAL"):
    return Device(
        id=device_id,
        device_no=f"DEV{device_id}",
        name="空压机",
        status=status,
    )


def make_order(status="PENDING", assignee_id=None, device=None, reporter=None):
    return WorkOrder(
        id=5,
        order_no="WO202612230001",
        device_id=10,
        reporter_id=1,
        assignee_id=assignee_id,
        title="设备异响",
        description="运行时持续异响",
        priority="HIGH",
        status=status,
        device=device or make_device(status="FAULT"),
        reporter=reporter or make_user(1, "USER"),
    )


def scalar_result(value):
    result = MagicMock()
    result.scalar_one_or_none.return_value = value
    result.scalar_one.return_value = value
    return result


@pytest.mark.asyncio
async def test_create_work_order_updates_device_and_writes_logs():
    db = make_db()
    device = make_device(status="NORMAL")
    db.execute.return_value = scalar_result(device)
    reporter = make_user(1, "USER")

    async def set_work_order_id():
        for call in db.add.call_args_list:
            if isinstance(call.args[0], WorkOrder):
                call.args[0].id = 5

    db.flush.side_effect = set_work_order_id
    order = await service.create_work_order(
        db,
        WorkOrderCreate(device_id=10, title="设备异响", description="持续异响"),
        reporter,
    )

    assert order.status == "PENDING"
    assert order.reporter_id == 1
    assert order.order_no.startswith("WO")
    assert device.status == "FAULT"
    logs = [call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], WorkOrderLog)]
    operations = [call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], OperationLog)]
    assert len(logs) == 1 and logs[0].action == "CREATE"
    assert len(operations) == 1 and operations[0].module == "work_order"
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once_with(
        order, attribute_names=["created_at", "updated_at", "completed_at"]
    )


@pytest.mark.asyncio
async def test_create_work_order_rejects_missing_or_disabled_device():
    data = WorkOrderCreate(device_id=10, title="故障", description="描述")
    reporter = make_user(1, "USER")

    db = make_db()
    db.execute.return_value = scalar_result(None)
    with pytest.raises(service.WorkOrderBusinessError, match="设备不存在"):
        await service.create_work_order(db, data, reporter)

    db.execute.return_value = scalar_result(make_device(status="DISABLED"))
    with pytest.raises(service.WorkOrderBusinessError, match="停用设备"):
        await service.create_work_order(db, data, reporter)
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_work_order_records_changed_fields():
    db = make_db()
    order = make_order()
    operator = make_user(1, "USER")

    await service.update_work_order(
        db, order, WorkOrderUpdate(title="新的故障标题", priority="URGENT"), operator
    )

    assert order.title == "新的故障标题"
    assert order.priority == "URGENT"
    log = next(call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], WorkOrderLog))
    assert log.action == "UPDATE"
    assert "标题" in log.content and "优先级" in log.content


@pytest.mark.asyncio
async def test_update_completed_work_order_is_rejected():
    db = make_db()
    order = make_order(status="COMPLETED")

    with pytest.raises(service.WorkOrderBusinessError, match="已完成"):
        await service.update_work_order(
            db, order, WorkOrderUpdate(title="新标题"), make_user(1, "ADMIN")
        )


@pytest.mark.asyncio
async def test_only_admin_can_assign_active_repair_user():
    db = make_db()
    order = make_order()
    repair = make_user(2, "REPAIR")
    db.execute.return_value = scalar_result(repair)

    with pytest.raises(service.WorkOrderPermissionError):
        await service.assign_work_order(db, order, repair.id, make_user(3, "USER"))

    result = await service.assign_work_order(
        db, order, repair.id, make_user(9, "ADMIN"), "下午到场"
    )
    assert result.status == "ASSIGNED"
    assert result.assignee_id == repair.id
    assert result.assignee is repair
    log = next(call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], WorkOrderLog))
    assert log.action == "ASSIGN" and "下午到场" in log.content


@pytest.mark.asyncio
async def test_assignment_rejects_non_repair_user():
    db = make_db()
    db.execute.return_value = scalar_result(make_user(2, "USER"))

    with pytest.raises(service.WorkOrderBusinessError, match="角色不符合要求"):
        await service.assign_work_order(
            db, make_order(), 2, make_user(9, "ADMIN")
        )


@pytest.mark.asyncio
async def test_process_requires_assignee_and_assigned_state():
    db = make_db()
    order = make_order(status="ASSIGNED", assignee_id=2)
    repair = make_user(2, "REPAIR")

    with pytest.raises(service.WorkOrderPermissionError):
        await service.process_work_order(db, order, make_user(3, "REPAIR"))
    with pytest.raises(service.WorkOrderBusinessError, match="已分配"):
        await service.process_work_order(
            db, make_order(status="PENDING", assignee_id=2), repair
        )

    result = await service.process_work_order(db, order, repair, "已到现场")
    assert result.status == "PROCESSING"
    assert result.device.status == "MAINTENANCE"
    log = next(call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], WorkOrderLog))
    assert log.action == "START" and log.content == "已到现场"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("remaining_status", "expected_device_status"),
    [([], "NORMAL"), (["ASSIGNED"], "FAULT"), (["PROCESSING"], "MAINTENANCE")],
)
async def test_complete_sets_device_status_from_remaining_active_orders(
    remaining_status, expected_device_status
):
    db = make_db()
    order = make_order(status="PROCESSING", assignee_id=2)
    result = MagicMock()
    result.scalars.return_value.all.return_value = remaining_status
    db.execute.return_value = result

    completed = await service.complete_work_order(
        db, order, make_user(2, "REPAIR"), "已更换轴承"
    )

    assert completed.status == "COMPLETED"
    assert completed.completed_at is not None
    assert completed.device.status == expected_device_status
    log = next(call.args[0] for call in db.add.call_args_list if isinstance(call.args[0], WorkOrderLog))
    assert log.action == "COMPLETE" and log.content == "已更换轴承"


@pytest.mark.asyncio
async def test_complete_checks_assignee_and_processing_state():
    db = make_db()
    with pytest.raises(service.WorkOrderPermissionError):
        await service.complete_work_order(
            db,
            make_order(status="PROCESSING", assignee_id=2),
            make_user(3, "REPAIR"),
        )
    with pytest.raises(service.WorkOrderBusinessError, match="处理中"):
        await service.complete_work_order(
            db, make_order(status="ASSIGNED", assignee_id=2), make_user(2, "REPAIR")
        )


@pytest.mark.asyncio
async def test_commit_failure_rolls_back():
    db = make_db()
    order = make_order(status="ASSIGNED", assignee_id=2)
    db.commit.side_effect = RuntimeError("database unavailable")

    with pytest.raises(RuntimeError):
        await service.process_work_order(db, order, make_user(2, "REPAIR"))

    db.rollback.assert_awaited_once()


def test_visibility_rules_by_role():
    order = make_order(assignee_id=2)
    admin = make_user(9, "ADMIN")
    reporter = make_user(1, "USER")
    assignee = make_user(2, "REPAIR")
    other_user = make_user(3, "USER")

    assert service.can_view_work_order(admin, order)
    assert service.can_view_work_order(reporter, order)
    assert service.can_view_work_order(assignee, order)
    assert not service.can_view_work_order(other_user, order)
    assert not service.can_edit_work_order(assignee, order)
