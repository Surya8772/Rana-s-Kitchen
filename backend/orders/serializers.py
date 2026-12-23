from rest_framework import serializers

from .models import Order, OrderItem


class OrderItemSerializer(serializers.ModelSerializer):
    line_total_paise = serializers.IntegerField(read_only=True)

    class Meta:
        model = OrderItem
        fields = ["name", "price_paise", "quantity", "line_total_paise"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    item_count = serializers.SerializerMethodField()
    table_number = serializers.IntegerField(
        source="table_session.table.number", read_only=True
    )

    class Meta:
        model = Order
        fields = [
            "id",
            "status",
            "table_number",
            "total_paise",
            "item_count",
            "created_at",
            "items",
        ]

    def get_item_count(self, obj) -> int:
        return sum(item.quantity for item in obj.items.all())
