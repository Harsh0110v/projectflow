from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import settings
from app.core.security import (
    hash_password, verify_password,
    create_access_token, decode_access_token,
)


def make_token(**changes):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "1",
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    payload.update(changes)

    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def test_password_hashing():
    password = "TestPassword123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("WrongPassword", hashed)


def test_password_hash_salt():
    assert hash_password("TestPassword123") != hash_password("TestPassword123")


def test_valid_token():
    assert decode_access_token(create_access_token(1)) == 1


def test_expired_token():
    token = make_token(
        exp=datetime.now(timezone.utc) - timedelta(minutes=1)
    )
    assert decode_access_token(token) is None


def test_wrong_signature():
    token = jwt.encode(
        {"sub": "1"},
        "incorrect-secret-key-for-security-testing",
        algorithm=settings.jwt_algorithm,
    )
    assert decode_access_token(token) is None


@pytest.mark.parametrize("subject", ["0", "-1", "invalid", ""])
def test_invalid_subject(subject):
    assert decode_access_token(make_token(sub=subject)) is None


@pytest.mark.parametrize("token", ["", "invalid-token", "abc.def.ghi"])
def test_invalid_token(token):
    assert decode_access_token(token) is None


@pytest.mark.parametrize("claim", ["sub", "iat", "exp"])
def test_missing_claim(claim):
    payload = jwt.decode(
        make_token(),
        settings.jwt_secret_key.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
    )
    del payload[claim]

    token = jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )

    assert decode_access_token(token) is None