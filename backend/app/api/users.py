from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_current_user, require_admin
from app.models.user import User
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.user import (
    UserAdminResponse,
    UserAdminUpdate,
    UserListResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.services.user_service import (
    get_user_by_username,
    create_user,
    verify_password,
    list_users,
    update_user_by_admin,
)
from sqlalchemy import select
from app.models.user import User
from fastapi import Query
from app.core.security import create_access_token

router = APIRouter(
    prefix="/users",
    tags=["用户管理"]
)


@router.post(
    "/register",
    response_model=UserResponse
)
async def register_user(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    # 1. 检查用户名是否已经存在
    existing_user = await get_user_by_username(
        db,
        user_data.username
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="用户名已经存在"
        )

    # 2. 创建用户
    try:
        user = await create_user(
            db=db,
            username=user_data.username,
            password=user_data.password,
            real_name=user_data.real_name
        )
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    # 3. 返回注册结果
    return UserResponse(
        id=user.id,
        username=user.username,
        real_name=user.real_name,
        role=user.role
    )


@router.post("/login", tags=["用户登录"])
async def login_user(user_data: UserLogin, db: AsyncSession = Depends(get_db)):
    # 1. 根据用户名查询用户
    user = await get_user_by_username(db, user_data.username)

    # 2. 检查用户是否存在
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 3. 验证密码
    if not verify_password(user_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    # 4. 检查账号状态
    if user.status != 1:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    # 5. 生成 JWT Token
    access_token = create_access_token({
        "sub": str(user.id),
        "username": user.username,
        "role": user.role
    })

    # 6. 返回登录结果
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "role": user.role
        }
    }

@router.get("/me", response_model=UserResponse)
async def get_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    获取当前登录用户信息
    """
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        real_name=current_user.real_name,
        role=current_user.role
    )


@router.get("/", response_model=UserListResponse)
async def list_users_api(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    users, total = await list_users(db, skip=skip, limit=limit)
    return {"items": users, "total": total, "skip": skip, "limit": limit}


@router.patch("/{user_id}", response_model=UserAdminResponse)
async def update_user_api(
    user_id: int,
    data: UserAdminUpdate,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="用户不存在")
    try:
        return await update_user_by_admin(db, user, data, current_admin)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
