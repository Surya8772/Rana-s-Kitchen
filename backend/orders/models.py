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

    table_session = models.ForeignKey(
        TableSession, on_delete=models.CASCADE, related_name="orders"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_PLACED
    )
    # Client-generated key so a double tap or retry cannot create a second order.
    idempotency_key = models.CharField(max_length=64)
    total_paise = models.PositiveIntegerField()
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
