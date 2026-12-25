"""Credential loading utilities.

Secrets should be provided through environment variables or a secret manager.
Never commit real API keys or tokens.
"""

import os


def get_secret(name: str, default: str | None = None) -> str | None:
    return os.getenv(name, default)


class Credentials:
    youtube_client_id = get_secret("YOUTUBE_CLIENT_ID")
    youtube_client_secret = get_secret("YOUTUBE_CLIENT_SECRET")
    jwt_secret = get_secret("JWT_SECRET")
