"""交互式创建第一个管理员账号。

运行：python scripts/bootstrap_admin.py --username admin
"""

import argparse
import asyncio
import getpass
from pathlib import Path
import sys


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy.exc import IntegrityError

from app.core.database import AsyncSessionLocal, engine
from app.models.user import User
from app.services.user_service import get_user_by_username, hash_password


def parse_args():
    parser = argparse.ArgumentParser(description="创建 FixOps 初始管理员")
    parser.add_argument("--username", required=True, help="管理员用户名（3-50 位）")
    parser.add_argument("--real-name", default="系统管理员", help="管理员姓名")
    return parser.parse_args()


async def create_admin(username: str, real_name: str, password: str) -> int:
    async with AsyncSessionLocal() as db:
        if await get_user_by_username(db, username):
            print("用户名已存在，请使用其他用户名，或在管理界面调整现有账号。")
            return 1

        user = User(
            username=username,
            password_hash=hash_password(password),
            real_name=real_name,
            role="ADMIN",
            status=1,
        )
        db.add(user)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            print("用户名已存在，创建失败。")
            return 1
        except Exception:
            await db.rollback()
            raise

    print(f"管理员 {username} 创建成功。")
    return 0


async def async_main() -> int:
    args = parse_args()
    username = args.username.strip()
    real_name = args.real_name.strip()
    if not 3 <= len(username) <= 50:
        print("用户名长度需要为 3-50 位。")
        return 2
    if not 1 <= len(real_name) <= 50:
        print("姓名长度需要为 1-50 位。")
        return 2

    password = getpass.getpass("请输入管理员密码（至少 8 位）：")
    if len(password) < 8:
        print("管理员密码至少需要 8 位。")
        return 2
    if password != getpass.getpass("请再次输入密码："):
        print("两次输入的密码不一致。")
        return 2
    return await create_admin(username, real_name, password)


if __name__ == "__main__":
    async def run():
        try:
            return await async_main()
        finally:
            await engine.dispose()

    raise SystemExit(asyncio.run(run()))
