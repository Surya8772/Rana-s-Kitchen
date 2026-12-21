from django.contrib import admin
from .models import RestaurantSettings


@admin.register(RestaurantSettings)
class RestaurantSettingsAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "phone", "email", "gst_number", "fssai_number")
    fields = (
        "name",
        "tagline",
        "address",
        "phone",
        "email",
        "gst_number",
        "fssai_number",
        "gst_rate_percent",
    )

    def has_add_permission(self, request):
        return not RestaurantSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
