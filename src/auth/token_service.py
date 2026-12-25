"""Token service foundation.

JWT implementation will be connected here once the API layer is added.
"""

from datetime import datetime, timedelta, timezone


class TokenService:
    def __init__(self, secret: str):
        self.secret = secret

    def token_expiry(self, minutes: int = 60):
        return datetime.now(timezone.utc) + timedelta(minutes=minutes)
