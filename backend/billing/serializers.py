from rest_framework import serializers

from .models import Bill, BillLine, BillRequest, Payment, WhatsAppDelivery


class WhatsAppDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = WhatsAppDelivery
        fields = [
            "id",
            "phone_number",
            "status",
            "provider_message_id",
            "attempt_count",
            "last_error",
            "created_at",
            "updated_at",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "method",
            "amount_paise",
            "status",
            "gateway_order_id",
            "gateway_payment_id",
            "paid_at",
            "created_at",
        ]


class BillLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillLine
        fields = ["name", "unit_price_paise", "quantity", "line_total_paise"]


class BillSerializer(serializers.ModelSerializer):
    lines = BillLineSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    deliveries = WhatsAppDeliverySerializer(many=True, read_only=True)
    table_number = serializers.IntegerField(
        source="table_session.table.number", read_only=True
    )

    class Meta:
        model = Bill
        fields = [
            "id",
            "invoice_number",
            "financial_year",
            "status",
            "table_number",
            "restaurant_name",
            "restaurant_address",
            "restaurant_phone",
            "restaurant_email",
            "gst_number",
            "fssai_number",
            "subtotal_paise",
            "discount_paise",
            "tax_rate_percent",
            "gst_inclusive",
            "cgst_paise",
            "sgst_paise",
            "round_off_paise",
            "total_paise",
            "created_at",
            "whatsapp_number",
            "whatsapp_consent",
            "whatsapp_opt_out",
            "lines",
            "payments",
            "deliveries",
        ]


class BillRequestSerializer(serializers.ModelSerializer):
    table_number = serializers.IntegerField(
        source="table_session.table.number", read_only=True
    )

    class Meta:
        model = BillRequest
        fields = [
            "id",
            "table_session_id",
            "table_number",
            "status",
            "requested_by_staff",
            "whatsapp_number",
            "whatsapp_consent",
            "created_at",
        ]
