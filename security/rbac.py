"""Role based access control for Stickman Studio."""

ROLE_PERMISSIONS = {
    "admin": {"*"},
    "creator": {"generate", "render", "upload"},
    "viewer": {"read"},
}


def has_permission(role: str, permission: str) -> bool:
    permissions = ROLE_PERMISSIONS.get(role, set())
    return "*" in permissions or permission in permissions
