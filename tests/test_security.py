
from app.core.security import hash_password, verify_password


def test_password_is_hashed():
    password = "Test123!"
    hashed_password = hash_password(password)

    assert hashed_password != password


def test_correct_password_is_verified():
    password = "Test123!"
    hashed_password = hash_password(password)

    assert verify_password(password, hashed_password) is True


def test_wrong_password_is_rejected():
    password = "Test123!"
    hashed_password = hash_password(password)

    assert verify_password("Wrong123!", hashed_password) is False
