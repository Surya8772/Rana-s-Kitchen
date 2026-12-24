from django.contrib.auth import get_user_model
from rest_framework import serializers

from restaurant.models import RestaurantSettings

from .permissions import get_staff_role

User = get_user_model()


class StaffUserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    must_change_password = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "is_active",
            "is_superuser",
            "role",
            "must_change_password",
            "date_joined",
        ]

    def get_role(self, obj) -> str | None:
        return get_staff_role(obj)

    def get_must_change_password(self, obj) -> bool:
        profile = getattr(obj, "staff_profile", None)
        return bool(profile.must_change_password) if profile else False


class AdminSettingsSerializer(serializers.ModelSerializer):
    table_count = serializers.IntegerField(min_value=1, max_value=50, required=False)

    class Meta:
        model = RestaurantSettings
        fields = [
            "name",
            "tagline",
            "address",
            "phone",
            "email",
            "gst_number",
            "fssai_number",
            "gst_rate_percent",
            "gst_inclusive",
            "default_idle_timeout_minutes",
            "table_pin_enabled",
            "table_count",
        ]
