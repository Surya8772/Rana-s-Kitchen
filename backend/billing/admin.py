from django.contrib import admin, messages

from .models import (
    Bill,
    BillLine,
    BillRequest,
    CreditNote,
    InvoiceSequence,
    Payment,
    WhatsAppDelivery,
)
from .services import record_counter_payment


class BillLineInline(admin.TabularInline):
    model = BillLine
    extra = 0
    readonly_fields = ("name", "unit_price_paise", "quantity", "line_total_paise")


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = (
        "method",
        "amount_paise",
        "status",
        "gateway_order_id",
        "gateway_payment_id",
        "recorded_by",
        "paid_at",
    )
    can_delete = False


@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "table_session", "status", "total_paise", "created_at")
    list_filter = ("status", "financial_year")
    search_fields = ("invoice_number", "table_session__table__number")
    readonly_fields = ("invoice_number", "financial_year", "created_at")
    inlines = [BillLineInline, PaymentInline]
    actions = ["mark_paid_cash", "mark_paid_upi"]

    @admin.action(description="Record Cash payment and settle selected bills")
    def mark_paid_cash(self, request, queryset):
        self._settle_selected(request, queryset, Payment.METHOD_CASH)

    @admin.action(description="Record UPI (counter) payment and settle selected bills")
    def mark_paid_upi(self, request, queryset):
        self._settle_selected(request, queryset, Payment.METHOD_UPI_COUNTER)

    def _settle_selected(self, request, queryset, method):
        settled = 0
        for bill in queryset:
            try:
                record_counter_payment(bill, method, request.user)
                settled += 1
            except ValueError as exc:
                self.message_user(
                    request,
                    f"{bill.invoice_number}: {exc}",
                    level=messages.WARNING,
                )
        if settled:
            self.message_user(
                request,
                f"Settled {settled} bill(s) via {method}.",
                level=messages.SUCCESS,
            )


@admin.register(BillRequest)
class BillRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "table_session", "status", "requested_by_staff", "created_at")
    list_filter = ("status",)


@admin.register(InvoiceSequence)
class InvoiceSequenceAdmin(admin.ModelAdmin):
    list_display = ("financial_year", "last_number")


@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ("credit_note_number", "bill", "amount_paise", "created_by", "created_at")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "bill", "method", "amount_paise", "status", "paid_at")
    list_filter = ("method", "status")
    search_fields = ("bill__invoice_number", "gateway_order_id", "gateway_payment_id")


@admin.register(WhatsAppDelivery)
class WhatsAppDeliveryAdmin(admin.ModelAdmin):
    list_display = ("id", "bill", "phone_number", "status", "attempt_count", "updated_at")
    list_filter = ("status",)
    search_fields = ("bill__invoice_number", "phone_number", "provider_message_id")
