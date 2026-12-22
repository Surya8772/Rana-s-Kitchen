import os

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle

from .models import Table, TableSession
from .serializers import TableSessionSerializer


SESSION_COOKIE_NAME = "ranas_table_session"


def get_site_domain():
    return os.getenv("SITE_DOMAIN", "localhost")


class SessionCreateThrottle(AnonRateThrottle):
    """Rate limit session creation to prevent abuse."""
    rate = "30/minute"


class ValidateTableView(APIView):
    """Validate a QR token and return table info."""

    def get(self, request, token):
        try:
            table = Table.objects.get(qr_token=token, active=True)
        except Table.DoesNotExist:
            return Response(
                {
                    "valid": False,
                    "error": "Invalid or rotated QR code. Please ask staff for help.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            {
                "valid": True,
                "table_number": table.number,
                "table_label": table.label,
                "qr_url": f"https://{get_site_domain()}/t/{token}",
            }
        )


class SessionCreateView(APIView):
    """Create or join a table session. Sets an HttpOnly session cookie."""

    throttle_classes = [SessionCreateThrottle]

    def post(self, request):
        token = request.data.get("token")
        if not token:
            return Response(
                {"error": "Token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            table = Table.objects.get(qr_token=token, active=True)
        except Table.DoesNotExist:
            return Response(
                {
                    "error": "Invalid or rotated QR code. Please ask staff for help."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        # Find an open session for this table, or create one.
        session = (
            TableSession.objects.filter(table=table, status=TableSession.STATUS_OPEN)
            .first()
        )
        if session is None or session.is_expired():
            if session is not None and session.is_expired():
                session.close(reason="idle expiry")
            session = TableSession.objects.create(table=table)

        session.touch()

        serializer = TableSessionSerializer(session)
        response = Response(serializer.data, status=status.HTTP_200_OK)

        # Set HttpOnly, Secure, SameSite cookie.
        secure = os.getenv("DJANGO_DEBUG", "true") != "true"
        response.set_cookie(
            SESSION_COOKIE_NAME,
            str(session.id),
            httponly=True,
            secure=secure,
            samesite="Lax",
            max_age=session.idle_timeout_minutes * 60,
        )
        return response


class SessionCurrentView(APIView):
    """Get the current session from the cookie."""

    def get(self, request):
        session_id = request.COOKIES.get(SESSION_COOKIE_NAME)
        if not session_id:
            return Response(
                {"error": "No active session."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            session = TableSession.objects.select_related("table").get(
                id=session_id
            )
        except TableSession.DoesNotExist:
            return Response(
                {"error": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if session.status != TableSession.STATUS_OPEN or session.is_expired():
            if session.status == TableSession.STATUS_OPEN:
                session.close(reason="idle expiry")
            return Response(
                {"error": "Session expired or closed."},
                status=status.HTTP_410_GONE,
            )

        session.touch()
        serializer = TableSessionSerializer(session)
        return Response(serializer.data)


class SessionCloseView(APIView):
    """Close a session (staff action)."""

    def post(self, request):
        session_id = request.COOKIES.get(SESSION_COOKIE_NAME)
        if not session_id:
            return Response(
                {"error": "No active session."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            session = TableSession.objects.get(id=session_id)
        except TableSession.DoesNotExist:
            return Response(
                {"error": "Session not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        session.close(reason="staff close")
        response = Response({"status": "closed"})
        response.delete_cookie(SESSION_COOKIE_NAME)
        return response
