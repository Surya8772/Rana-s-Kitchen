from django.contrib import admin

from .models import Order, OrderEvent, OrderItem, WaiterCall


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("name", "price_paise", "quantity", "note")


class OrderEventInline(admin.TabularInline):
    model = OrderEvent
    extra = 0
    readonly_fields = ("actor", "from_status", "to_status", "note", "created_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "table_session", "status", "total_paise", "created_at")
    list_filter = ("status",)
    search_fields = ("id", "table_session__table__number")
    inlines = [OrderItemInline, OrderEventInline]


@admin.register(WaiterCall)
class WaiterCallAdmin(admin.ModelAdmin):
    list_display = ("id", "table_session", "status", "acknowledged_by", "created_at")
    list_filter = ("status",)
    search_fields = ("table_session__table__number",)
