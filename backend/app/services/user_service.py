from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext
from app.models.user import User
from sqlalchemy.exc import IntegrityError
from app.schemas.user import UserAdminUpdate

# 密码哈希工具
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)

# 密码加密
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

# 检查用户名是否存在
async def get_user_by_username(
    db: AsyncSession,
    username: str
):
    result = await db.execute(
        select(User).where(User.username == username)
    )

    return result.scalar_one_or_none()

# 创建用户
async def create_user(
    db: AsyncSession,
    username: str,
    password: str,
    real_name: str
):
    user = User(
        username=username,
        password_hash=hash_password(password),
        real_name=real_name,
        role="USER",
        status=1
    )

    try:
        db.add(user)
        await db.commit()
        await db.refresh(user)

        return user

    except IntegrityError:
        await db.rollback()
        raise ValueError("用户名已经存在")
    except Exception:
        await db.rollback()
        raise

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证用户输入的密码是否正确
    """
    return pwd_context.verify(plain_password, hashed_password)


async def list_users(
    db: AsyncSession, *, skip: int = 0, limit: int = 20
) -> tuple[list[User], int]:
    total = int((await db.execute(select(func.count(User.id)))).scalar_one())
    result = await db.execute(
        select(User).order_by(User.id.desc()).offset(skip).limit(limit)
    )
    return list(result.scalars().all()), total


async def update_user_by_admin(
    db: AsyncSession,
    user: User,
    data: UserAdminUpdate,
    operator: User,
) -> User:
    changes = data.model_dump(exclude_unset=True)
    if user.id == operator.id and (
        changes.get("status") == 0 or changes.get("role", "ADMIN") != "ADMIN"
    ):
        raise ValueError("不能禁用当前登录管理员或降低自己的角色")
    if (
        user.role.upper() == "ADMIN"
        and user.status == 1
        and (changes.get("role", "ADMIN") != "ADMIN" or changes.get("status", 1) == 0)
    ):
        active_admins = int(
            (
                await db.execute(
                    select(func.count(User.id)).where(
                        func.upper(User.role) == "ADMIN", User.status == 1
                    )
                )
            ).scalar_one()
        )
        if active_admins <= 1:
            raise ValueError("系统至少需要保留一个启用的管理员")

    for field, value in changes.items():
        setattr(user, field, value)
    try:
        await db.commit()
        await db.refresh(user)
        return user
    except Exception:
        await db.rollback()
        raise
