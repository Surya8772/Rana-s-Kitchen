from rest_framework import serializers

from .models import Order, OrderEvent, OrderItem, WaiterCall


class OrderItemSerializer(serializers.ModelSerializer):
    line_total_paise = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["name", "price_paise", "quantity", "note", "line_total_paise"]


class OrderEventSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = OrderEvent
        fields = ["id", "actor_name", "from_status", "to_status", "note", "created_at"]

    def get_actor_name(self, obj) -> str:
        return obj.actor.username if obj.actor else "Customer"


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    events = OrderEventSerializer(many=True, read_only=True)
    item_count = serializers.SerializerMethodField()
    table_number = serializers.IntegerField(
        source="table_session.table.number", read_only=True
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "status",
            "payment_status",
            "paid_at",
            "table_number",
            "total_paise",
            "note",
            "cancel_reason",
            "item_count",
            "created_at",
            "items",
            "events",
        ]

    def get_item_count(self, obj) -> int:
        return sum(item.quantity for item in obj.items.all())


class WaiterCallSerializer(serializers.ModelSerializer):
    table_number = serializers.IntegerField(
        source="table_session.table.number", read_only=True
    )
    acknowledged_by_name = serializers.SerializerMethodField()

    class Meta:
        model = WaiterCall
        fields = [
            "id",
            "table_number",
            "status",
            "created_at",
            "acknowledged_at",
            "acknowledged_by_name",
        ]

    def get_acknowledged_by_name(self, obj) -> str | None:
        return obj.acknowledged_by.username if obj.acknowledged_by else None
