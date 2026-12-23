import pytest
from pydantic import ValidationError

from app.schemas.user import UserRegister


def test_user_register_success():
    user = UserRegister(
        username="test003",
        password="12345678",
        real_name="测试用户"
    )

    assert user.username == "test003"
    assert user.real_name == "测试用户"


def test_username_too_short():
    with pytest.raises(ValidationError):
        UserRegister(
            username="ab",
            password="12345678",
            real_name="测试用户"
        )


def test_password_too_short():
    with pytest.raises(ValidationError):
        UserRegister(
            username="test003",
            password="123",
            real_name="测试用户"
        )


def test_real_name_empty():
    with pytest.raises(ValidationError):
        UserRegister(
            username="test003",
            password="12345678",
            real_name=""
        )