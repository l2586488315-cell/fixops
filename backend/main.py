from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from app.core.database import engine
from app.api.router import api_router

@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(
    title="FixOps",
    description="AI 智能设备运维与故障分析平台",
    version="1.0.0",
    lifespan=lifespan,
)

# 注册统一 API 路由
app.include_router(api_router, prefix="/api")

@app.get("/")
async def home():
    return {
        "success": True,
        "message": "FixOps 后端启动成功！"
    }

@app.get("/health")
async def health():
    return {
        "success": True,
        "status": "healthy"
    }

@app.get("/db-tests")
async def database_test():
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text("SELECT DATABASE()")
            )
            database_name = result.scalar()

        return {
            "success": True,
            "message": "MySQL 连接成功",
            "database": database_name
        }

    except Exception as e:
        return {
            "success": False,
            "message": "MySQL 连接失败",
            "error": str(e)
        }
