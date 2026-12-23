from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("name", "price_paise", "quantity")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "table_session", "status", "total_paise", "created_at")
    list_filter = ("status",)
    search_fields = ("id", "table_session__table__number")
    inlines = [OrderItemInline]
