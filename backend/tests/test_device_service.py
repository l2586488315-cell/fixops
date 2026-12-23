
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.schemas.device import DeviceCreate, DeviceUpdate
from app.services.device_service import (
    create_device,
    get_device_by_id,
    get_devices,
    update_device,
    delete_device
)


def make_db():
    db = MagicMock()
    db.add = MagicMock()
    db.delete = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    db.execute = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_create_device():
    """测试新增设备"""

    db = make_db()

    device_data = DeviceCreate(
        device_no="DEV001",
        name="测试设备"
    )

    device = await create_device(db, device_data)

    assert device.device_no == "DEV001"
    assert device.name == "测试设备"
    db.add.assert_called_once()
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_duplicate_device():
    """测试重复设备编号时回滚"""

    db = make_db()

    db.commit.side_effect = IntegrityError(
        "INSERT",
        {},
        Exception("Duplicate entry")
    )

    device_data = DeviceCreate(
        device_no="DEV001",
        name="测试设备"
    )

    with pytest.raises(IntegrityError):
        await create_device(db, device_data)

    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_device_by_id():
    """测试根据 ID 查询设备"""

    db = make_db()

    expected_device = SimpleNamespace(id=1, name="测试设备")

    result = MagicMock()
    result.scalar_one_or_none.return_value = expected_device
    db.execute.return_value = result

    device = await get_device_by_id(db, 1)

    assert device.id == 1
    assert device.name == "测试设备"



@pytest.mark.asyncio
async def test_get_devices():
    """测试设备列表查询"""

    db = make_db()

    expected_devices = [
        SimpleNamespace(id=1, status="FAULT"),
        SimpleNamespace(id=2, status="NORMAL")
    ]

    result = MagicMock()
    result.scalars.return_value.all.return_value = expected_devices
    db.execute.return_value = result

    devices = await get_devices(db, skip=0, limit=20)

    assert len(devices) == 2


@pytest.mark.asyncio
async def test_get_devices_with_status():
    """测试按设备状态查询"""

    db = make_db()

    expected_devices = [
        SimpleNamespace(id=1, status="FAULT")
    ]

    result = MagicMock()
    result.scalars.return_value.all.return_value = expected_devices
    db.execute.return_value = result

    devices = await get_devices(
        db,
        skip=0,
        limit=20,
        status="FAULT"
    )

    assert len(devices) == 1
    assert devices[0].status == "FAULT"


@pytest.mark.asyncio
async def test_update_device():
    """测试只修改指定字段"""

    db = make_db()

    device = SimpleNamespace(
        name="旧设备名称",
        brand="测试品牌"
    )

    update_data = DeviceUpdate(name="新设备名称")

    await update_device(db, device, update_data)

    assert device.name == "新设备名称"
    assert device.brand == "测试品牌"


@pytest.mark.asyncio
async def test_delete_device():
    """测试删除设备"""

    db = make_db()
    device = SimpleNamespace(id=1)

    result = await delete_device(db, device)

    assert result is True
    db.delete.assert_awaited_once_with(device)
    db.commit.assert_awaited_once()



from pydantic import ValidationError
from app.schemas.device import DeviceUpdate


def test_device_update_empty_data():
    """允许不提交任何修改字段"""
    data = DeviceUpdate()

    assert data.model_dump(exclude_unset=True) == {}


def test_device_update_name():
    """允许正常修改设备名称"""
    data = DeviceUpdate(name="新设备名称")

    assert data.name == "新设备名称"


def test_device_update_name_null():
    """禁止设备名称为 null"""
    with pytest.raises(ValidationError):
        DeviceUpdate(name=None)


def test_device_update_unknown_field():
    """禁止提交不存在的字段"""
    with pytest.raises(ValidationError):
        DeviceUpdate(unknown="测试数据")
