from django.contrib import admin
from .models import Table, TableSession


@admin.register(Table)
class TableAdmin(admin.ModelAdmin):
    list_display = ("number", "label", "active", "qr_token")
    list_editable = ("active",)
    search_fields = ("number", "label", "qr_token")
    list_filter = ("active",)
    actions = ["rotate_tokens"]

    def rotate_tokens(self, request, queryset):
        count = 0
        for table in queryset:
            table.rotate_token()
            count += 1
        self.message_user(request, f"Rotated QR tokens for {count} table(s).")

    rotate_tokens.short_description = "Rotate QR tokens for selected tables"  # type: ignore[attr-defined]


@admin.register(TableSession)
class TableSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "table", "status", "pin_enabled", "idle_timeout_minutes", "created_at")
    list_filter = ("status", "pin_enabled")
    search_fields = ("table__number", "id")
