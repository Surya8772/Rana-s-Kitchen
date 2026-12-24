from django.contrib import admin

from .models import Category, MenuAuditLog, MenuItem


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "sort_order")
    list_editable = ("sort_order",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "price_paise",
        "is_available",
        "image_is_placeholder",
        "is_jain_friendly",
        "spice_level",
    )
    list_filter = ("category", "is_available", "image_is_placeholder", "is_jain_friendly")
    list_editable = ("price_paise", "is_available")
    search_fields = ("name", "description")
    actions = ["revert_to_placeholder"]

    def save_model(self, request, obj, form, change):
        if "image" in form.changed_data:
            obj.image_is_placeholder = not bool(obj.image)
        super().save_model(request, obj, form, change)

    @admin.action(description="Revert selected items to placeholder image")
    def revert_to_placeholder(self, request, queryset):
        updated = queryset.update(image="", image_is_placeholder=True)
        self.message_user(request, f"Reverted {updated} item(s) to placeholder.")


@admin.register(MenuAuditLog)
class MenuAuditLogAdmin(admin.ModelAdmin):
    list_display = ("item", "field_name", "old_value", "new_value", "actor", "created_at")
    list_filter = ("field_name",)
    search_fields = ("item__name", "actor__username")
