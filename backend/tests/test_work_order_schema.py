import pytest
from pydantic import ValidationError

from app.schemas.work_order import (
    WorkOrderAction,
    WorkOrderAssign,
    WorkOrderCreate,
    WorkOrderTransition,
    WorkOrderUpdate,
)


def test_create_work_order_strips_text():
    data = WorkOrderCreate(
        device_id=1, title="  设备异响  ", description="  运行时持续异响  "
    )

    assert data.title == "设备异响"
    assert data.description == "运行时持续异响"
    assert data.priority == "MEDIUM"


@pytest.mark.parametrize("field", ["title", "description"])
def test_create_work_order_rejects_blank_text(field):
    payload = {"device_id": 1, "title": "故障", "description": "详细描述"}
    payload[field] = "   "

    with pytest.raises(ValidationError):
        WorkOrderCreate(**payload)


def test_create_work_order_rejects_invalid_priority():
    with pytest.raises(ValidationError):
        WorkOrderCreate(
            device_id=1, title="故障", description="描述", priority="CRITICAL"
        )


def test_update_rejects_state_and_assignee_fields():
    with pytest.raises(ValidationError):
        WorkOrderUpdate(status="COMPLETED")
    with pytest.raises(ValidationError):
        WorkOrderUpdate(assignee_id=2)


@pytest.mark.parametrize("field", ["title", "description", "priority"])
def test_update_rejects_explicit_null(field):
    with pytest.raises(ValidationError):
        WorkOrderUpdate(**{field: None})


def test_update_with_no_fields_is_valid():
    assert WorkOrderUpdate().model_dump(exclude_unset=True) == {}


def test_action_payloads_validate_bounds():
    with pytest.raises(ValidationError):
        WorkOrderAssign(assignee_id=0)
    with pytest.raises(ValidationError):
        WorkOrderAction(content="x" * 2001)
    with pytest.raises(ValidationError):
        WorkOrderTransition(target_status="CLOSED")
