from datetime import datetime, timedelta, timezone

import pytest
from jose import JWTError, jwt

from app.core import security
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_argon2_and_verifies():
    hashed = hash_password("correct horse battery")
    assert hashed.startswith("$argon2")
    assert hashed != "correct horse battery"
    assert verify_password("correct horse battery", hashed)
    assert not verify_password("wrong password", hashed)


def test_same_password_hashes_differently():
    assert hash_password("same-password") != hash_password("same-password")


def test_token_round_trip_keeps_subject():
    token = create_access_token("42")
    payload = decode_access_token(token)
    assert payload["sub"] == "42"
    assert payload["exp"] > datetime.now(timezone.utc).timestamp()


def test_token_signed_with_other_secret_is_rejected():
    forged = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        "not-the-server-secret",
        algorithm="HS256",
    )
    with pytest.raises(JWTError):
        decode_access_token(forged)


def test_expired_token_is_rejected():
    expired = jwt.encode(
        {"sub": "1", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        security.settings.jwt_secret,
        algorithm=security.settings.jwt_algorithm,
    )
    with pytest.raises(JWTError):
        decode_access_token(expired)
