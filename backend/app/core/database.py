from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.engine import URL

from app.core.config import settings


# ORM 声明基类
class Base(DeclarativeBase):
    pass


DATABASE_URL = URL.create(
    drivername="mysql+asyncmy",
    username=settings.DB_USER,
    password=settings.DB_PASSWORD,
    host=settings.DB_HOST,
    port=settings.DB_PORT,
    database=settings.DB_NAME,
    query={"charset": "utf8mb4"},
)


# 创建数据库引擎
engine = create_async_engine(
    DATABASE_URL,
    echo=settings.DB_ECHO,
    pool_pre_ping=True,
    connect_args={
        "allow_public_key_retrieval": settings.DB_ALLOW_PUBLIC_KEY_RETRIEVAL
    },
)


# 创建数据库会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)


# 为每个请求提供独立数据库会话
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
