
from app.core.security import create_access_token, verify_access_token


def test_create_and_verify_token():
    # 模拟用户登录成功后的身份信息
    user_data = {
        "sub": "1001",
        "username": "test_user"
    }

    # 生成 Token
    token = create_access_token(user_data)

    # 验证 Token
    payload = verify_access_token(token)

    assert payload is not None
    assert payload["sub"] == "1001"
    assert payload["username"] == "test_user"


def test_invalid_token():
    # 使用错误的 Token
    payload = verify_access_token("invalid.token.value")

    assert payload is None
