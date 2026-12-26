import base64
from io import BytesIO

import qrcode
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle

from restaurant.models import RestaurantSettings
from staff.models import StaffProfile
from staff.permissions import has_staff_role

from .models import Table, TableSession
from .serializers import TableSessionSerializer
from .sessions import SESSION_COOKIE_NAME, get_open_session, get_session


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
                "qr_url": f"{settings.SITE_URL}/t/{token}",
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
            rs = RestaurantSettings.load()
            timeout = rs.default_idle_timeout_minutes if rs else 240
            pin_on = rs.table_pin_enabled if rs else False
            session = TableSession.objects.create(
                table=table,
                idle_timeout_minutes=timeout,
                pin_enabled=pin_on,
            )

        session.touch()

        serializer = TableSessionSerializer(session)
        response = Response(serializer.data, status=status.HTTP_200_OK)

        # Set HttpOnly, Secure, SameSite cookie.
        response.set_cookie(
            SESSION_COOKIE_NAME,
            str(session.id),
            httponly=True,
            secure=settings.SESSION_COOKIE_SECURE,
            samesite=settings.SESSION_COOKIE_SAMESITE,
            max_age=session.idle_timeout_minutes * 60,
        )
        return response


class SessionCurrentView(APIView):
    """Get the current session from the cookie."""

    def get(self, request):
        session = get_open_session(request)
        if session is None:
            return Response(
                {"error": "No open table session. Scan the table QR code again."},
                status=status.HTTP_404_NOT_FOUND,
            )

        session.touch()
        serializer = TableSessionSerializer(session)
        return Response(serializer.data)


class SessionCloseView(APIView):
    """Close a session (staff action)."""

    def post(self, request):
        if not (request.user.is_authenticated and request.user.is_staff):
            return Response({"error": "Staff only."}, status=status.HTTP_403_FORBIDDEN)

        session_id = request.data.get("session_id")
        if session_id is not None:
            session = TableSession.objects.filter(id=session_id).first()
        else:
            session = get_session(request)

        if session is None:
            return Response(
                {"error": "No active session."},
                status=status.HTTP_404_NOT_FOUND,
            )

        session.close(reason="staff close")
        response = Response({"status": "closed"})
        response.delete_cookie(
            SESSION_COOKIE_NAME,
            samesite=settings.SESSION_COOKIE_SAMESITE,
        )
        return response


class AdminTableQrsView(APIView):
    """Owner-only: list tables with their QR URLs and base64 PNG QR images."""

    def get(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return Response(
                {"error": "Owner access required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        tables = Table.objects.all().order_by("number")
        payload = []
        for table in tables:
            qr_url = f"{settings.SITE_URL}/t/{table.qr_token}"
            img = qrcode.make(qr_url)
            buf = BytesIO()
            img.save(buf, format="PNG")
            qr_data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
            payload.append(
                {
                    "id": table.id,
                    "number": table.number,
                    "label": table.label,
                    "active": table.active,
                    "qr_url": qr_url,
                    "qr_data_url": qr_data_url,
                }
            )
        return Response(payload)
