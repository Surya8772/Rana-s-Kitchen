"""Session cookie lookup shared by any endpoint that acts for a table."""

from .models import TableSession

SESSION_COOKIE_NAME = "ranas_table_session"


def get_session(request):
    """Return this request's TableSession row (any status), or None.

    The cookie is untrusted input: a non-numeric value must not raise.
    """
    session_id = request.COOKIES.get(SESSION_COOKIE_NAME)
    if not session_id:
        return None
    try:
        return (
            TableSession.objects.select_related("table").filter(id=session_id).first()
        )
    except (ValueError, TypeError):
        return None


def get_open_session(request):
    """Return this request's open, unexpired TableSession, or None."""
    session = get_session(request)
    if session is None or session.status != TableSession.STATUS_OPEN:
        return None
    if session.is_expired():
        session.close(reason="idle expiry")
        return None
    return session
