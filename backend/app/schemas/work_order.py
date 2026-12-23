from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


WorkOrderStatus = Literal["PENDING", "ASSIGNED", "PROCESSING", "COMPLETED"]
WorkOrderPriority = Literal["LOW", "MEDIUM", "HIGH", "URGENT"]


def _strip_required(value: str | None, field_name: str) -> str:
    if value is None:
        raise ValueError(f"{field_name}不能为空")
    value = value.strip()
    if not value:
        raise ValueError(f"{field_name}不能为空")
    return value


class WorkOrderDeviceBrief(BaseModel):
    id: int
    device_no: str
    name: str
    location: str | None

    model_config = ConfigDict(from_attributes=True)


class WorkOrderUserBrief(BaseModel):
    id: int
    username: str
    real_name: str
    role: str

    model_config = ConfigDict(from_attributes=True)


class WorkOrderCreate(BaseModel):
    device_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=5000)
    priority: WorkOrderPriority = "MEDIUM"

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "description")
    @classmethod
    def validate_required_text(cls, value: str, info):
        return _strip_required(value, "工单标题" if info.field_name == "title" else "故障描述")


class WorkOrderUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, min_length=1, max_length=5000)
    priority: WorkOrderPriority | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "description")
    @classmethod
    def validate_required_text(cls, value: str | None, info):
        return _strip_required(value, "工单标题" if info.field_name == "title" else "故障描述")

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, value: str | None):
        if value is None:
            raise ValueError("优先级不能为空")
        return value


class WorkOrderAssign(BaseModel):
    assignee_id: int = Field(gt=0)
    remark: str | None = Field(default=None, max_length=500)

    model_config = ConfigDict(extra="forbid")


class WorkOrderAction(BaseModel):
    content: str | None = Field(default=None, max_length=2000)

    model_config = ConfigDict(extra="forbid")


class WorkOrderTransition(WorkOrderAction):
    target_status: WorkOrderStatus
    assignee_id: int | None = Field(default=None, gt=0)


class WorkOrderResponse(BaseModel):
    id: int
    order_no: str
    device_id: int
    reporter_id: int
    assignee_id: int | None
    title: str
    description: str
    priority: str
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    device: WorkOrderDeviceBrief
    reporter: WorkOrderUserBrief
    assignee: WorkOrderUserBrief | None

    model_config = ConfigDict(from_attributes=True)


class WorkOrderListResponse(BaseModel):
    items: list[WorkOrderResponse]
    total: int
    skip: int
    limit: int


class WorkOrderLogResponse(BaseModel):
    id: int
    work_order_id: int
    operator_id: int
    action: str
    content: str | None
    created_at: datetime
    operator: WorkOrderUserBrief

    model_config = ConfigDict(from_attributes=True)
