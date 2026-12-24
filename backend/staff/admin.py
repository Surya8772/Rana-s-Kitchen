from django.contrib import admin

from .models import StaffProfile


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "must_change_password", "failed_login_attempts", "locked_until")
    list_filter = ("role", "must_change_password")
    search_fields = ("user__username",)
