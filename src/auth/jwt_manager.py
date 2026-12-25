"""JWT authentication utilities for Stickman Studio.

Provides token creation and validation hooks for future API authentication.
"""

import os
from datetime import datetime, timedelta, timezone

try:
    import jwt
except ImportError:
    jwt = None


class JWTManager:
    def __init__(self, secret=None, algorithm="HS256"):
        self.secret = secret or os.getenv("JWT_SECRET", "change-me")
        self.algorithm = algorithm

    def create_access_token(self, subject: str, expires_minutes: int = 60):
        payload = {
            "sub": subject,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=expires_minutes),
            "iat": datetime.now(timezone.utc),
        }

        if jwt is None:
            return payload

        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def verify_token(self, token):
        if jwt is None:
            return token

        return jwt.decode(token, self.secret, algorithms=[self.algorithm])
