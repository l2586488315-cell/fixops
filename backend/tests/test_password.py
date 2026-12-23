from app.services.user_service import hash_password, pwd_context


def test_password_hash():
    password = "12345678"

    hashed_password = hash_password(password)

    # 哈希值不能等于原始密码
    assert hashed_password != password

    # 哈希值必须能够通过密码验证
    assert pwd_context.verify(password, hashed_password)


def test_different_hash_for_same_password():
    password = "12345678"

    hash1 = hash_password(password)
    hash2 = hash_password(password)

    # 相同密码每次生成的哈希值也不同
    assert hash1 != hash2