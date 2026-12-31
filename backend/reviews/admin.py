from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "rating", "customer_name", "created_at")
    list_filter = ("rating",)
    search_fields = ("customer_name", "comment")
    readonly_fields = ("created_at",)
