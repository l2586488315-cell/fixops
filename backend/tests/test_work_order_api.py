from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services import work_order_service as service
from main import app


NOW = datetime(2026, 12, 23, 10, 0, 0)


def make_user(user_id=9, role="ADMIN"):
    return User(
        id=user_id,
        username=f"user{user_id}",
        password_hash="hash",
        real_name=f"用户{user_id}",
        role=role,
        status=1,
    )


def make_order(status="PENDING", assignee_id=None):
    assignee = (
        SimpleNamespace(id=assignee_id, username="repair", real_name="维修员", role="REPAIR")
        if assignee_id
        else None
    )
    return SimpleNamespace(
        id=5,
        order_no="WO202612230001",
        device_id=10,
        reporter_id=1,
        assignee_id=assignee_id,
        title="设备异响",
        description="运行时持续异响",
        priority="HIGH",
        status=status,
        created_at=NOW,
        updated_at=NOW,
        completed_at=None,
        device=SimpleNamespace(
            id=10, device_no="DEV010", name="空压机", location="一号厂房"
        ),
        reporter=SimpleNamespace(id=1, username="reporter", real_name="报修人", role="USER"),
        assignee=assignee,
    )


async def override_get_db():
    yield AsyncMock()


@pytest.fixture
def current_user():
    return make_user()


@pytest.fixture
def client(current_user):
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: current_user
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_create_work_order_api(client, monkeypatch):
    async def mock_create(db, data, reporter):
        assert data.title == "设备异响"
        return make_order()

    monkeypatch.setattr(service, "create_work_order", mock_create)
    response = client.post(
        "/api/work-orders/",
        json={"device_id": 10, "title": "设备异响", "description": "运行时持续异响"},
    )

    assert response.status_code == 201
    assert response.json()["order_no"] == "WO202612230001"
    assert response.json()["device"]["name"] == "空压机"


def test_create_work_order_validates_payload(client):
    response = client.post(
        "/api/work-orders/",
        json={
            "device_id": 10,
            "title": "故障",
            "description": "描述",
            "priority": "UNKNOWN",
        },
    )
    assert response.status_code == 422


def test_list_work_orders_api(client, monkeypatch):
    async def mock_list(db, user, **filters):
        assert filters["status"] == "PENDING"
        return [make_order()], 1

    monkeypatch.setattr(service, "list_work_orders", mock_list)
    response = client.get("/api/work-orders/?status=PENDING")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["id"] == 5


def test_list_rejects_invalid_filter(client):
    assert client.get("/api/work-orders/?status=CLOSED").status_code == 422


def test_detail_hides_other_users_order(current_user, monkeypatch):
    current_user.id = 3
    current_user.role = "USER"
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: current_user

    async def mock_get(db, order_id, for_update=False):
        return make_order()

    monkeypatch.setattr(service, "get_work_order_by_id", mock_get)
    with TestClient(app) as test_client:
        response = test_client.get("/api/work-orders/5")
    app.dependency_overrides.clear()

    assert response.status_code == 403


def test_assign_non_admin_returns_403(client, current_user, monkeypatch):
    current_user.role = "USER"
    current_user.id = 1

    async def mock_get(db, order_id, for_update=False):
        return make_order()

    async def denied(*args, **kwargs):
        raise service.WorkOrderPermissionError("只有管理员可以分配工单")

    monkeypatch.setattr(service, "get_work_order_by_id", mock_get)
    monkeypatch.setattr(service, "assign_work_order", denied)
    response = client.post("/api/work-orders/5/assign", json={"assignee_id": 2})

    assert response.status_code == 403
    assert "管理员" in response.json()["detail"]


def test_invalid_transition_returns_409(client, monkeypatch):
    async def mock_get(db, order_id, for_update=False):
        return make_order()

    monkeypatch.setattr(service, "get_work_order_by_id", mock_get)
    response = client.post(
        "/api/work-orders/5/transition", json={"target_status": "COMPLETED"}
    )

    assert response.status_code == 409


def test_process_work_order_api(client, current_user, monkeypatch):
    current_user.id = 2
    current_user.role = "REPAIR"

    async def mock_get(db, order_id, for_update=False):
        return make_order(status="ASSIGNED", assignee_id=2)

    async def mock_process(db, order, operator, content):
        assert content == "已到现场"
        return make_order(status="PROCESSING", assignee_id=2)

    monkeypatch.setattr(service, "get_work_order_by_id", mock_get)
    monkeypatch.setattr(service, "process_work_order", mock_process)
    response = client.post(
        "/api/work-orders/5/process", json={"content": "已到现场"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "PROCESSING"


def test_work_order_logs_api(client, monkeypatch):
    async def mock_get(db, order_id, for_update=False):
        return make_order()

    async def mock_logs(db, order_id):
        return [
            SimpleNamespace(
                id=1,
                work_order_id=order_id,
                operator_id=9,
                action="CREATE",
                content="创建工单",
                created_at=NOW,
                operator=SimpleNamespace(id=9, username="admin", real_name="管理员", role="ADMIN"),
            )
        ]

    monkeypatch.setattr(service, "get_work_order_by_id", mock_get)
    monkeypatch.setattr(service, "list_work_order_logs", mock_logs)
    response = client.get("/api/work-orders/5/logs")

    assert response.status_code == 200
    assert response.json()[0]["action"] == "CREATE"
    assert response.json()[0]["operator"]["real_name"] == "管理员"
