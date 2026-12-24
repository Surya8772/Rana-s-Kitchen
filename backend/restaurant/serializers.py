from rest_framework import serializers

from .models import RestaurantSettings


class RestaurantSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = RestaurantSettings
        fields = [
            "id",
            "name",
            "tagline",
            "address",
            "phone",
            "email",
            "gst_number",
            "fssai_number",
            "gst_rate_percent",
            "gst_inclusive",
        ]
