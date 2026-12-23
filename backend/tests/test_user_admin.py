from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.user import UserAdminUpdate
from app.services import user_service
from main import app


def make_user(user_id, role):
    return User(
        id=user_id,
        username=f"user{user_id}",
        password_hash="hash",
        real_name=f"用户{user_id}",
        role=role,
        status=1,
    )


def make_db():
    db = MagicMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    return db


def test_admin_update_requires_a_field_and_rejects_nulls():
    with pytest.raises(ValidationError):
        UserAdminUpdate()
    with pytest.raises(ValidationError):
        UserAdminUpdate(role=None)
    with pytest.raises(ValidationError):
        UserAdminUpdate(role="ROOT")


@pytest.mark.asyncio
async def test_admin_cannot_disable_or_demote_self():
    db = make_db()
    admin = make_user(1, "ADMIN")

    with pytest.raises(ValueError, match="不能禁用当前登录管理员"):
        await user_service.update_user_by_admin(
            db, admin, UserAdminUpdate(status=0), admin
        )
    with pytest.raises(ValueError, match="不能禁用当前登录管理员"):
        await user_service.update_user_by_admin(
            db, admin, UserAdminUpdate(role="USER"), admin
        )


@pytest.mark.asyncio
async def test_admin_can_change_user_role():
    db = make_db()
    target = make_user(2, "USER")

    result = await user_service.update_user_by_admin(
        db, target, UserAdminUpdate(role="REPAIR"), make_user(1, "ADMIN")
    )

    assert result.role == "REPAIR"
    db.commit.assert_awaited_once()


def test_non_admin_cannot_list_users():
    normal_user = make_user(2, "USER")

    async def override_db():
        yield AsyncMock()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: normal_user
    with TestClient(app) as client:
        response = client.get("/api/users/")
    app.dependency_overrides.clear()

    assert response.status_code == 403
    assert response.json()["detail"] == "需要管理员权限"
