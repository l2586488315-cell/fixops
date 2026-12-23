
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api.deps import get_current_user
from app.models.user import User


@pytest.mark.asyncio
async def test_missing_token():
    """没有携带 Token，应当拒绝访问"""

    db = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=None,
            db=db
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "请先登录"


@pytest.mark.asyncio
async def test_invalid_token():
    """携带错误 Token，应当拒绝访问"""

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials="invalid.token.value"
    )

    db = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=credentials,
            db=db
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "登录凭证无效或已过期"


from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_user_not_found():
    """Token 有效，但数据库中找不到对应用户"""

    token = create_access_token({"sub": "9999"})

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token
    )

    db = AsyncMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute.return_value = result

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=credentials,
            db=db
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "用户不存在或账号已被禁用"


@pytest.mark.asyncio
async def test_disabled_user():
    """Token 有效，但用户账号已经被禁用"""

    token = create_access_token({"sub": "2"})

    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token
    )

    db = AsyncMock()
    result = MagicMock()

    disabled_user = MagicMock()
    disabled_user.status = 0

    result.scalar_one_or_none.return_value = disabled_user
    db.execute.return_value = result

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=credentials,
            db=db
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "用户不存在或账号已被禁用"
