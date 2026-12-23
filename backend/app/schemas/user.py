from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

class UserRegister(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=50,
        description="用户名"
    )

    password: str = Field(
        min_length=6,
        max_length=100,
        description="登录密码"
    )

    real_name: str = Field(
        min_length=1,
        max_length=50,
        description="真实姓名"
    )

class UserResponse(BaseModel):
    id: int
    username: str
    real_name: str
    role: str

class UserLogin(BaseModel):
    username: str = Field(
        min_length=3,
        max_length=50,
        description="用户名"
    )

    password: str = Field(
        min_length=6,
        max_length=100,
        description="登录密码"
    )


UserRole = Literal["ADMIN", "REPAIR", "USER"]


class UserAdminResponse(BaseModel):
    id: int
    username: str
    real_name: str
    role: str
    status: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserAdminUpdate(BaseModel):
    role: UserRole | None = None
    status: Literal[0, 1] | None = None
    real_name: str | None = Field(default=None, min_length=1, max_length=50)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def require_change(self):
        if not self.model_fields_set:
            raise ValueError("至少需要提交一个修改字段")
        for field in self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} 不能为空")
        return self


class UserListResponse(BaseModel):
    items: list[UserAdminResponse]
    total: int
    skip: int
    limit: int
