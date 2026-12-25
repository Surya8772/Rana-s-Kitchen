from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from restaurant.models import RestaurantSettings
from tables.models import Table

from .models import StaffProfile
from .permissions import get_staff_role, has_staff_role
from .serializers import AdminSettingsSerializer, StaffUserSerializer

User = get_user_model()

MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15


class StaffLoginThrottle(AnonRateThrottle):
    """Rate-limit staff login attempts."""

    rate = "10/minute"


def _sync_role_group(user, role: str) -> None:
    group, _ = Group.objects.get_or_create(name=role)
    role_names = {c[0] for c in StaffProfile.ROLE_CHOICES}
    user.groups.remove(*user.groups.filter(name__in=role_names))
    user.groups.add(group)


class StaffLoginView(APIView):
    """Authenticate a staff member with rate limiting and account lockout."""

    authentication_classes: list = []
    permission_classes: list = []
    throttle_classes = [StaffLoginThrottle]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"csrf": "ok", "csrf_token": get_token(request)})

    def post(self, request):
        username = str(request.data.get("username") or "").strip()
        password = str(request.data.get("password") or "")
        if not username or not password:
            return Response(
                {"error": "Username and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        candidate = User.objects.filter(username=username).first()
        profile = getattr(candidate, "staff_profile", None) if candidate else None
        if profile and profile.is_locked():
            return Response(
                {"error": "Account temporarily locked due to failed logins. Try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_staff or not user.is_active:
            if profile is not None:
                profile.failed_login_attempts += 1
                if profile.failed_login_attempts >= MAX_FAILED_LOGINS:
                    profile.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
                profile.save(update_fields=["failed_login_attempts", "locked_until", "updated_at"])
            return Response(
                {"error": "Invalid username or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if profile is not None and (profile.failed_login_attempts or profile.locked_until):
            profile.failed_login_attempts = 0
            profile.locked_until = None
            profile.save(update_fields=["failed_login_attempts", "locked_until", "updated_at"])

        login(request, user)
        return Response({**StaffUserSerializer(user).data, "csrf_token": get_token(request)})


class StaffLogoutView(APIView):
    """Log out the current staff user."""

    def post(self, request):
        logout(request)
        return Response({"status": "logged_out"})


class StaffMeView(APIView):
    """Return the authenticated staff user and role."""

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        role = get_staff_role(request.user)
        if role is None:
            return Response({"error": "Authentication required."}, status=status.HTTP_403_FORBIDDEN)
        return Response({**StaffUserSerializer(request.user).data, "csrf_token": get_token(request)})


class StaffChangePasswordView(APIView):
    """Allow an authenticated staff member to change their password."""

    def post(self, request):
        if get_staff_role(request.user) is None:
            return Response({"error": "Authentication required."}, status=status.HTTP_403_FORBIDDEN)

        current_pw = str(request.data.get("current_password") or "")
        new_pw = str(request.data.get("new_password") or "")
        if not request.user.check_password(current_pw):
            return Response(
                {"error": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            validate_password(new_pw, request.user)
        except DjangoValidationError as exc:
            return Response({"error": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        request.user.set_password(new_pw)
        request.user.save(update_fields=["password"])
        update_session_auth_hash(request, request.user)
        profile = getattr(request.user, "staff_profile", None)
        if profile is not None and profile.must_change_password:
            profile.must_change_password = False
            profile.save(update_fields=["must_change_password", "updated_at"])
        return Response(StaffUserSerializer(request.user).data)


class AdminStaffListCreateView(APIView):
    """Owner-only: list or create staff accounts."""

    def get(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return Response({"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN)
        users = User.objects.filter(is_staff=True).select_related("staff_profile").order_by("username")
        return Response(StaffUserSerializer(users, many=True).data)

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return Response({"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN)

        username = str(request.data.get("username") or "").strip()
        password = str(request.data.get("password") or "")
        role = str(request.data.get("role") or StaffProfile.ROLE_KITCHEN)
        valid_roles = {c[0] for c in StaffProfile.ROLE_CHOICES}
        if not username:
            return Response({"error": "Username is required."}, status=status.HTTP_400_BAD_REQUEST)
        if role not in valid_roles:
            return Response({"error": "Invalid role."}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(username=username).exists():
            return Response({"error": "Username already exists."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(password)
        except DjangoValidationError as exc:
            return Response({"error": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            user = User.objects.create_user(username=username, password=password, is_staff=True)
            StaffProfile.objects.create(user=user, role=role, must_change_password=True)
            _sync_role_group(user, role)

        return Response(StaffUserSerializer(user).data, status=status.HTTP_201_CREATED)


class AdminStaffDetailView(APIView):
    """Owner-only: update staff role, active status, or reset password."""

    def patch(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return Response({"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN)

        target = get_object_or_404(User, pk=pk, is_staff=True)
        profile, _ = StaffProfile.objects.get_or_create(
            user=target,
            defaults={
                "role": StaffProfile.ROLE_OWNER if target.is_superuser else StaffProfile.ROLE_KITCHEN,
                "must_change_password": False,
            },
        )

        if "is_active" in request.data:
            new_active = bool(request.data["is_active"])
            if target.id == request.user.id and not new_active:
                return Response(
                    {"error": "You cannot deactivate your own account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            target.is_active = new_active
            target.save(update_fields=["is_active"])

        if "role" in request.data:
            new_role = str(request.data["role"])
            valid_roles = {c[0] for c in StaffProfile.ROLE_CHOICES}
            if new_role not in valid_roles:
                return Response({"error": "Invalid role."}, status=status.HTTP_400_BAD_REQUEST)
            if target.id == request.user.id and new_role != StaffProfile.ROLE_OWNER:
                return Response(
                    {"error": "You cannot demote your own owner account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            profile.role = new_role
            profile.save(update_fields=["role", "updated_at"])
            _sync_role_group(target, new_role)

        if request.data.get("new_password"):
            new_pw = str(request.data["new_password"])
            try:
                validate_password(new_pw, target)
            except DjangoValidationError as exc:
                return Response({"error": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
            target.set_password(new_pw)
            target.save(update_fields=["password"])
            profile.must_change_password = True
            profile.failed_login_attempts = 0
            profile.locked_until = None
            profile.save(
                update_fields=[
                    "must_change_password",
                    "failed_login_attempts",
                    "locked_until",
                    "updated_at",
                ]
            )

        return Response(StaffUserSerializer(target).data)


class AdminSettingsView(APIView):
    """Owner-only: view and update restaurant and table settings."""

    def get(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return Response({"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN)
        settings_obj = RestaurantSettings.load()
        if settings_obj is None:
            settings_obj = RestaurantSettings.objects.create(
                name="RANA's Kitchen",
                address="Okni, Hazaribagh, Jharkhand",
            )
        data = AdminSettingsSerializer(settings_obj).data
        data["table_count"] = Table.objects.filter(active=True).count()
        return Response(data)

    def patch(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return Response({"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN)

        settings_obj = RestaurantSettings.load() or RestaurantSettings(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
        )
        serializer = AdminSettingsSerializer(settings_obj, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        table_count = serializer.validated_data.pop("table_count", None)
        with transaction.atomic():
            serializer.save()
            if table_count is not None:
                for num in range(1, table_count + 1):
                    Table.objects.update_or_create(
                        number=num,
                        defaults={"active": True, "label": f"Table {num}"},
                    )
                Table.objects.filter(number__gt=table_count).update(active=False)

        data = AdminSettingsSerializer(settings_obj).data
        data["table_count"] = Table.objects.filter(active=True).count()
        return Response(data)
