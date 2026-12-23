from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_access_token
from app.models.user import User


# 从请求头中读取 Bearer Token
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db)
):
    # 1. 检查请求是否携带 Token
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="请先登录",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 2. 验证 Token
    payload = verify_access_token(credentials.credentials)

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="登录凭证无效或已过期",
            headers={"WWW-Authenticate": "Bearer"}
        )

    # 3. 获取 Token 中的用户 ID
    subject = payload.get("sub")

    try:
        user_id = int(subject)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="登录凭证无效"
        )

    # 4. 根据用户 ID 查询数据库
    result = await db.execute(
        select(User).where(User.id == user_id)
    )

    user = result.scalar_one_or_none()

    # 5. 检查用户是否存在、是否被禁用
    if user is None or user.status != 1:
        raise HTTPException(
            status_code=401,
            detail="用户不存在或账号已被禁用"
        )

    # 6. 返回当前登录用户
    return user


async def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    """管理员接口统一权限依赖。"""
    if (current_user.role or "").upper() != "ADMIN":
        raise HTTPException(status_code=403, detail="需要管理员权限")
    return current_user
