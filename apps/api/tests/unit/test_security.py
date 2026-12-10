"""Unit tests for security utilities."""
import pytest
from app.core.security import hash_password, verify_password, create_access_token, decode_token
import uuid


def test_password_hash_and_verify():
    plain = "SecureP@ss123"
    hashed = hash_password(plain)
    assert hashed != plain
    assert verify_password(plain, hashed)


def test_wrong_password_fails():
    hashed = hash_password("correct-password")
    assert not verify_password("wrong-password", hashed)


def test_access_token_roundtrip():
    user_id = uuid.uuid4()
    email = "test@example.com"
    roles = ["MEMBER"]
    token = create_access_token(user_id, email, roles)
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == str(user_id)
    assert payload["email"] == email
    assert payload["type"] == "access"


def test_invalid_token_returns_none():
    assert decode_token("invalid.jwt.token") is None


def test_tampered_token_returns_none():
    user_id = uuid.uuid4()
    token = create_access_token(user_id, "a@b.com", [])
    # Tamper with the payload
    parts = token.split(".")
    tampered = parts[0] + "." + "tampered" + "." + parts[2]
    assert decode_token(tampered) is None
