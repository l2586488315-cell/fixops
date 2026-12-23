
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, field_validator


# 设备状态允许的取值
DeviceStatus = Literal[
    "NORMAL",
    "FAULT",
    "MAINTENANCE",
    "DISABLED"
]


# 新增设备时接收的数据
class DeviceCreate(BaseModel):
    device_no: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=100)
    category: str | None = Field(default=None, max_length=50)
    brand: str | None = Field(default=None, max_length=50)
    model: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=200)
    status: DeviceStatus = "NORMAL"
    description: str | None = None


# 修改设备时接收的数据

# 修改设备时接收的数据
class DeviceUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )
    category: str | None = Field(default=None, max_length=50)
    brand: str | None = Field(default=None, max_length=50)
    model: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=200)
    status: DeviceStatus | None = None
    description: str | None = None

    # 禁止额外字段，避免错误提交未知数据
    model_config = ConfigDict(extra="forbid")
    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if value is None:
            raise ValueError("设备名称不能为空")
        return value


# 返回给前端的设备信息
class DeviceResponse(BaseModel):
    id: int
    device_no: str
    name: str
    category: str | None
    brand: str | None
    model: str | None
    location: str | None
    status: str
    description: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
