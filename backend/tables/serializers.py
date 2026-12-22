from rest_framework import serializers

from .models import Table, TableSession


class TableSerializer(serializers.ModelSerializer):
    class Meta:
        model = Table
        fields = ["id", "number", "label", "qr_token", "active"]


class TableValidateSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=128)
    table_number = serializers.IntegerField(read_only=True)
    table_label = serializers.CharField(read_only=True, allow_blank=True)
    valid = serializers.BooleanField(read_only=True)


class TableSessionSerializer(serializers.ModelSerializer):
    table_number = serializers.IntegerField(source="table.number", read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = TableSession
        fields = [
            "id",
            "table",
            "table_number",
            "status",
            "pin",
            "pin_enabled",
            "idle_timeout_minutes",
            "is_expired",
            "created_at",
        ]
        read_only_fields = ["id", "table", "status", "created_at"]
