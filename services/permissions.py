"""Role policy for the current administrator route surface."""


ROLE_PERMISSIONS = {
    "super_admin": {"*"},
    "network_owner": {"*"},
    "administrator": {"*"},
    "finance_manager": {
        "dashboard:read", "payments:read", "expenses:read", "expenses:write", "reports:read",
    },
    "customer_support": {
        "dashboard:read", "customers:read", "customers:write", "subscriptions:read",
        "subscriptions:write", "devices:read", "payments:read",
    },
    "network_technician": {
        "dashboard:read", "devices:read", "devices:write", "subscriptions:read",
    },
}

PLATFORM_PERMISSIONS = {"super_admin", "network_owner"}


def admin_request_permission(path, method):
    """Map an existing admin URL and HTTP method to a role permission."""
    parts = [part for part in path.strip("/").split("/") if part]
    if parts[:3] == ["admin", "api", "system-subscription"]:
        return "platform:billing:write" if method != "GET" else "platform:billing:read"
    if len(parts) >= 4 and parts[:3] == ["admin", "api", "reports"]:
        return "reports:read"
    if len(parts) >= 3 and parts[:2] == ["admin", "api"]:
        resource = parts[2]
        if resource == "session":
            return None
        if resource == "offers":
            resource = "packages"
        operation = "read" if method == "GET" else "write"
        return f"{resource}:{operation}"
    page_resources = {
        "admin": "dashboard",
        "packages": "packages",
        "payments": "payments",
        "customers": "customers",
        "devices": "devices",
        "subscriptions": "subscriptions",
        "settings": "settings",
        "reports": "reports",
    }
    if parts and parts[0] == "admin":
        page = parts[1] if len(parts) > 1 else "admin"
        resource = page_resources.get(page, "dashboard")
        operation = "read" if method == "GET" else "write"
        return f"{resource}:{operation}"
    return None


def role_allows(role, permission):
    if permission is None:
        return True
    if permission.startswith("platform:"):
        return role in PLATFORM_PERMISSIONS
    grants = ROLE_PERMISSIONS.get(role, set())
    resource = permission.split(":", 1)[0]
    return "*" in grants or permission in grants or f"{resource}:*" in grants
