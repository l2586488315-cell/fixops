from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.user import User
from app.services.user_service import (
    get_user_by_username,
    create_user
)


def make_db():
    db = MagicMock()
    db.add = MagicMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    db.execute = AsyncMock()
    return db


@pytest.mark.asyncio
async def test_get_user_by_username():
    db = make_db()

    fake_user = User(
        id=1,
        username="test001",
        password_hash="fake_hash",
        real_name="测试用户",
        role="USER",
        status=1
    )

    result = MagicMock()
    result.scalar_one_or_none.return_value = fake_user
    db.execute.return_value = result

    user = await get_user_by_username(db, "test001")

    assert user.username == "test001"
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_user():
    db = make_db()

    async def fake_refresh(user):
        user.id = 100

    db.refresh.side_effect = fake_refresh

    user = await create_user(
        db=db,
        username="test004",
        password="12345678",
        real_name="测试用户4"
    )

    assert user.id == 100
    assert user.username == "test004"
    assert user.password_hash != "12345678"

    db.add.assert_called_once()
    db.commit.assert_awaited_once()
    db.refresh.assert_awaited_once()


from sqlalchemy.exc import IntegrityError


@pytest.mark.asyncio
async def test_create_user_duplicate():
    db = make_db()

    db.commit.side_effect = IntegrityError(
        statement="INSERT INTO users",
        params={},
        orig=Exception("Duplicate entry")
    )

    with pytest.raises(ValueError, match="用户名已经存在"):
        await create_user(
            db=db,
            username="test001",
            password="12345678",
            real_name="重复用户"
        )

    db.rollback.assert_awaited_once()
