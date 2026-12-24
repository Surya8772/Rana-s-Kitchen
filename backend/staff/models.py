from django.conf import settings
from django.db import models
from django.utils import timezone


class StaffProfile(models.Model):
    """Role, forced password change, and login lockout state for staff users."""

    ROLE_OWNER = "owner"
    ROLE_CASHIER = "cashier"
    ROLE_KITCHEN = "kitchen"
    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_CASHIER, "Cashier"),
        (ROLE_KITCHEN, "Kitchen"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="staff_profile"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_KITCHEN)
    must_change_password = models.BooleanField(default=True)
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Staff profile"
        verbose_name_plural = "Staff profiles"

    def is_locked(self) -> bool:
        return self.locked_until is not None and timezone.now() < self.locked_until

    def __str__(self):
        return f"{self.user.username} ({self.role})"
