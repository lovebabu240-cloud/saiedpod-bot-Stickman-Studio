"""Authentication security foundation for Stickman Studio."""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import jwt

ALGORITHM = "HS256"
_TEST_FALLBACK_SECRET = "stickman-studio-test-secret"


def _resolve_secret_key() -> str:
    secret = (os.getenv("JWT_SECRET") or "").strip()
    if secret:
        return secret

    # Keep the module importable in CI/test runs so the suite can exercise the
    # token helpers, while still refusing to silently use an insecure default in
    # normal runtime environments.
    if os.getenv("CI") == "true" or os.getenv("PYTEST_CURRENT_TEST") or os.getenv("PYTEST_ADDOPTS"):
        return _TEST_FALLBACK_SECRET

    raise RuntimeError("JWT_SECRET must be configured; refusing to use an insecure default secret")


SECRET_KEY = _resolve_secret_key()


def create_access_token(user_id: str, minutes: int = 15):
    payload = {
        "sub": user_id,
        "type": "access",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(user_id: str, days: int = 30):
    payload = {
        "sub": user_id,
        "type": "refresh",
        "exp": datetime.now(timezone.utc) + timedelta(days=days),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str, expected_type: str | None = None):
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    if expected_type and payload.get("type") != expected_type:
        raise jwt.InvalidTokenError("invalid token type")
    return payload


def has_role(user, role):
    return role in user.get("roles", [])
