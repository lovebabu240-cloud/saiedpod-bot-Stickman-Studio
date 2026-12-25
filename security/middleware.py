"""Authentication middleware utilities."""
from .auth import verify_token


def authenticate_request(token: str):
    """Validate bearer token payload and return user claims."""
    try:
        payload = verify_token(token)
        return payload
    except Exception as exc:
        raise PermissionError("Invalid authentication token") from exc
