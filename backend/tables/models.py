import secrets
import string
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


def generate_token(length=32):
    """Generate a non-sequential, high-entropy QR token."""
    return secrets.token_urlsafe(length)


def generate_pin():
    """Generate a random 4-digit PIN."""
    return "".join(secrets.choice(string.digits) for _ in range(4))


class Table(models.Model):
    """A physical table in the restaurant (1-8)."""

    number = models.PositiveSmallIntegerField(
        unique=True,
        validators=[MinValueValidator(1), MaxValueValidator(50)],
    )
    label = models.CharField(max_length=100, blank=True, default="")
    qr_token = models.CharField(max_length=128, unique=True, default=generate_token)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["number"]
        verbose_name = "Table"
        verbose_name_plural = "Tables"

    def rotate_token(self):
        self.qr_token = generate_token()
        self.save(update_fields=["qr_token", "updated_at"])

    def __str__(self):
        return f"Table {self.number}"


class TableSession(models.Model):
    """A customer session at a table. Shared by all phones at the same table."""

    STATUS_OPEN = "open"
    STATUS_CLOSED = "closed"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_CLOSED, "Closed"),
    ]

    table = models.ForeignKey(
        Table, on_delete=models.CASCADE, related_name="sessions"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN
    )
    pin = models.CharField(max_length=4, blank=True, null=True)
    pin_enabled = models.BooleanField(default=False)
    last_activity = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    idle_timeout_minutes = models.PositiveIntegerField(default=240)  # 4 hours
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Table session"
        verbose_name_plural = "Table sessions"

    def is_expired(self):
        if self.status != self.STATUS_OPEN:
            return True
        if self.idle_timeout_minutes <= 0:
            return False
        expiry = self.last_activity + timezone.timedelta(
            minutes=self.idle_timeout_minutes
        )
        return timezone.now() > expiry

    def close(self, reason=""):
        self.status = self.STATUS_CLOSED
        self.closed_at = timezone.now()
        self.save(update_fields=["status", "closed_at", "updated_at"])

    def touch(self):
        self.last_activity = timezone.now()
        self.save(update_fields=["last_activity", "updated_at"])

    def __str__(self):
        return f"Session {self.id} at Table {self.table.number}"
