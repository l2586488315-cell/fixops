
from fastapi import APIRouter

from app.api.users import router as users_router
from app.api.devices import router as devices_router
from app.api.work_orders import router as work_orders_router

api_router = APIRouter()

# 用户管理路由
api_router.include_router(users_router)

# 设备管理路由
api_router.include_router(devices_router)

# 维修工单路由
api_router.include_router(work_orders_router)
