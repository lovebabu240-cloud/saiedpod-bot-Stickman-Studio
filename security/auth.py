"""Authentication security foundation for Stickman Studio."""
import os
from datetime import datetime, timedelta, timezone
import jwt

SECRET_KEY = os.getenv("JWT_SECRET", "change-me")
ALGORITHM = "HS256"


def create_access_token(user_id: str, minutes: int = 15):
    payload = {"sub": user_id, "type": "access", "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes)}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(user_id: str, days: int = 30):
    payload = {"sub": user_id, "type": "refresh", "exp": datetime.now(timezone.utc) + timedelta(days=days)}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str):
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


def has_role(user, role):
    return role in user.get("roles", [])
