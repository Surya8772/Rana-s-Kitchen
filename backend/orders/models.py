from django.conf import settings
from django.db import models
from django.db.models import CheckConstraint, Q, UniqueConstraint

from tables.models import TableSession


class Order(models.Model):
    """A customer order placed from one table session."""

    STATUS_PLACED = "placed"
    STATUS_PREPARING = "preparing"
    STATUS_READY = "ready"
    STATUS_SERVED = "served"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PLACED, "Placed"),
        (STATUS_PREPARING, "Preparing"),
        (STATUS_READY, "Ready to serve"),
        (STATUS_SERVED, "Served"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    PAYMENT_PENDING = "pending"
    PAYMENT_PAID = "paid"
    PAYMENT_FAILED = "failed"
    PAYMENT_CHOICES = [
        (PAYMENT_PENDING, "Pending"),
        (PAYMENT_PAID, "Paid"),
        (PAYMENT_FAILED, "Failed"),
    ]

    table_session = models.ForeignKey(
        TableSession, on_delete=models.CASCADE, related_name="orders"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PLACED
    )
    # Client-generated key so a double tap or retry cannot create a second order.
    idempotency_key = models.CharField(max_length=64)
    total_paise = models.PositiveIntegerField()
    note = models.CharField(max_length=500, blank=True, default="")
    cancel_reason = models.CharField(max_length=255, blank=True, default="")
    # Payment tracking: paid when settled at the counter or via payment gateway.
    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_CHOICES, default=PAYMENT_PENDING
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            UniqueConstraint(
                fields=["table_session", "idempotency_key"],
                name="unique_order_session_idempotency",
            ),
            CheckConstraint(check=Q(total_paise__gt=0), name="order_total_positive"),
        ]
        indexes = [
            models.Index(fields=["created_at"], name="order_created_at_idx"),
            models.Index(fields=["status", "created_at"], name="order_status_created_idx"),
        ]
        verbose_name = "Order"
        verbose_name_plural = "Orders"

    def __str__(self):
        return f"Order {self.pk} at Table {self.table_session.table.number}"


class OrderItem(models.Model):
    """A line on an order. Name and price are snapshots taken at order time."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    menu_item = models.ForeignKey(
        "menu.MenuItem", on_delete=models.SET_NULL, null=True, blank=True
    )
    name = models.CharField(max_length=200)
    price_paise = models.PositiveIntegerField()
    quantity = models.PositiveSmallIntegerField()
    note = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        constraints = [
            CheckConstraint(check=Q(quantity__gt=0), name="orderitem_quantity_positive"),
            CheckConstraint(check=Q(price_paise__gt=0), name="orderitem_price_positive"),
        ]
        verbose_name = "Order item"
        verbose_name_plural = "Order items"

    @property
    def line_total_paise(self):
        return self.price_paise * self.quantity

    def __str__(self):
        return f"{self.quantity} x {self.name}"


class OrderEvent(models.Model):
    """Audit log of every status/lifecycle change on an order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    from_status = models.CharField(max_length=20, blank=True, default="")
    to_status = models.CharField(max_length=20)
    note = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        verbose_name = "Order event"
        verbose_name_plural = "Order events"

    def __str__(self):
        return f"Order {self.order_id}: {self.from_status or 'new'} -> {self.to_status}"


class WaiterCall(models.Model):
    """Customer 'Call waiter' alert for a table session."""

    STATUS_OPEN = "open"
    STATUS_ACKNOWLEDGED = "acknowledged"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_ACKNOWLEDGED, "Acknowledged"),
    ]

    table_session = models.ForeignKey(
        TableSession, on_delete=models.CASCADE, related_name="waiter_calls"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN
    )
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Waiter call"
        verbose_name_plural = "Waiter calls"

    def __str__(self):
        return f"Waiter call from Table {self.table_session.table.number} ({self.status})"
