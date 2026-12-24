from .models import StaffProfile


def get_staff_role(user) -> str | None:
    """Return the staff role ('owner', 'cashier', 'kitchen') or None if not staff."""
    if not user or not user.is_authenticated or not user.is_active or not user.is_staff:
        return None
    if user.is_superuser:
        return StaffProfile.ROLE_OWNER
    profile = getattr(user, "staff_profile", None)
    if profile is not None:
        return profile.role
    return StaffProfile.ROLE_KITCHEN


def has_staff_role(user, *allowed_roles: str) -> bool:
    """True when user is active staff with one of the allowed roles."""
    role = get_staff_role(user)
    if role is None:
        return False
    if not allowed_roles:
        return True
    return role in allowed_roles
