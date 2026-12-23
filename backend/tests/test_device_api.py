
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from main import app
from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.device_service import (
    create_device,
    get_devices,
    get_device_by_id,
    update_device,
    delete_device
)


# 模拟数据库会话
async def override_get_db():
    yield AsyncMock()


# 模拟已登录用户
def override_get_current_user():
    return User(
        id=1,
        username="test002",
        password_hash="test_hash",
        real_name="测试用户",
        role="USER",
        status=1
    )


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_create_device_api(client, monkeypatch):
    """测试新增设备"""

    async def mock_create(db, data):
        return {
            "id": 1,
            "device_no": data.device_no,
            "name": data.name,
            "category": data.category,
            "brand": data.brand,
            "model": data.model,
            "location": data.location,
            "status": data.status,
            "description": data.description,
            "created_at": "2026-12-22T22:00:00",
            "updated_at": "2026-12-22T22:00:00"
        }

    monkeypatch.setattr(
        "app.api.devices.create_device",
        mock_create
    )

    response = client.post(
        "/api/devices/",
        json={
            "device_no": "DEV001",
            "name": "测试设备"
        }
    )

    assert response.status_code == 201
    assert response.json()["device_no"] == "DEV001"


def test_get_device_not_found(client, monkeypatch):
    """测试查询不存在的设备"""

    async def mock_get(db, device_id):
        return None

    monkeypatch.setattr(
        "app.api.devices.get_device_by_id",
        mock_get
    )

    response = client.get("/api/devices/999")

    assert response.status_code == 404


def test_update_device_not_found(client, monkeypatch):
    """测试修改不存在的设备"""

    async def mock_get(db, device_id):
        return None

    monkeypatch.setattr(
        "app.api.devices.get_device_by_id",
        mock_get
    )

    response = client.put(
        "/api/devices/999",
        json={"name": "新名称"}
    )

    assert response.status_code == 404


def test_update_device_conflict(client, monkeypatch):
    """测试修改设备时发生数据库冲突"""

    device = MagicMock()

    async def mock_get(db, device_id):
        return device

    async def mock_update(db, device, data):
        raise IntegrityError(
            "UPDATE",
            {},
            Exception("Duplicate entry")
        )

    monkeypatch.setattr(
        "app.api.devices.get_device_by_id",
        mock_get
    )

    monkeypatch.setattr(
        "app.api.devices.update_device",
        mock_update
    )

    response = client.put(
        "/api/devices/1",
        json={"name": "新名称"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "设备信息与现有数据冲突"



def mock_device():
    """构造模拟设备数据"""
    from datetime import datetime

    return {
        "id": 1,
        "device_no": "DEV001",
        "name": "测试设备",
        "category": "监控设备",
        "brand": "测试品牌",
        "model": "TEST-001",
        "location": "一号厂房",
        "status": "NORMAL",
        "description": "测试设备",
        "created_at": datetime(2026, 12, 22),
        "updated_at": datetime(2026, 12, 22)
    }


def test_get_devices_api(client, monkeypatch):
    """测试设备列表"""

    async def mock_get(db, skip, limit, status):
        return [mock_device()]

    monkeypatch.setattr(
        "app.api.devices.get_devices",
        mock_get
    )

    response = client.get("/api/devices/")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_device_api(client, monkeypatch):
    """测试查询设备详情"""

    async def mock_get(db, device_id):
        return mock_device()

    monkeypatch.setattr(
        "app.api.devices.get_device_by_id",
        mock_get
    )

    response = client.get("/api/devices/1")

    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_delete_device_api(client, monkeypatch):
    """测试删除设备"""

    async def mock_get(db, device_id):
        return mock_device()

    async def mock_delete(db, device):
        return True

    monkeypatch.setattr(
        "app.api.devices.get_device_by_id",
        mock_get
    )

    monkeypatch.setattr(
        "app.api.devices.delete_device",
        mock_delete
    )

    response = client.delete("/api/devices/1")

    assert response.status_code == 200
    assert response.json()["success"] is True


def test_unauthorized_device_api():
    """测试未登录不能访问设备接口"""

    client = TestClient(app)

    response = client.get("/api/devices/")

    assert response.status_code == 401



def test_get_devices_by_status(client, monkeypatch):
    """测试通过 API 筛选故障设备"""

    async def mock_get(db, skip, limit, status):
        assert status == "FAULT"
        return [mock_device()]

    monkeypatch.setattr(
        "app.api.devices.get_devices",
        mock_get
    )

    response = client.get(
        "/api/devices/?status=FAULT"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_devices_invalid_status(client):
    """测试不支持的设备状态"""

    response = client.get(
        "/api/devices/?status=UNKNOWN"
    )

    assert response.status_code == 422


def test_delete_device_referenced_by_work_order(client, monkeypatch):
    async def mock_get(db, device_id):
        return mock_device()

    async def mock_delete(db, device):
        raise IntegrityError("DELETE", {}, Exception("foreign key"))

    monkeypatch.setattr("app.api.devices.get_device_by_id", mock_get)
    monkeypatch.setattr("app.api.devices.delete_device", mock_delete)
    response = client.delete("/api/devices/1")

    assert response.status_code == 409
    assert "维修工单" in response.json()["detail"]
