"""Security layer tests."""
from security.auth import create_access_token, verify_token
from security.rbac import has_permission


def test_jwt_roundtrip():
    token = create_access_token("user-1")
    payload = verify_token(token)
    assert payload["sub"] == "user-1"


def test_permissions():
    assert has_permission("admin", "anything")
    assert has_permission("creator", "upload")
    assert not has_permission("viewer", "upload")
