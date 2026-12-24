from django.contrib import admin

from .models import Banner, Offer


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ("name", "discount_type", "discount_value", "min_order_paise", "is_active", "valid_from", "valid_until")
    list_filter = ("discount_type", "is_active")


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ("title", "theme_variant", "priority", "is_active", "starts_at", "ends_at")
    list_filter = ("theme_variant", "is_active")
