from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import CheckConstraint, Q, UniqueConstraint

from tables.models import TableSession


class InvoiceSequence(models.Model):
    """Per-financial-year sequential counter for gapless invoice numbers."""

    financial_year = models.CharField(max_length=9, unique=True)
    last_number = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Invoice sequence"
        verbose_name_plural = "Invoice sequences"

    def __str__(self):
        return f"FY {self.financial_year}: {self.last_number}"


class BillRequest(models.Model):
    """Customer or counter request to settle the table session bill."""

    STATUS_OPEN = "open"
    STATUS_FULFILLED = "fulfilled"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_FULFILLED, "Fulfilled"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    table_session = models.ForeignKey(
        TableSession, on_delete=models.CASCADE, related_name="bill_requests"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN
    )
    requested_by_staff = models.BooleanField(default=False)
    whatsapp_number = models.CharField(max_length=15, blank=True, default="")
    whatsapp_consent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Bill request"
        verbose_name_plural = "Bill requests"

    def __str__(self):
        return f"BillRequest #{self.id} for Table {self.table_session.table.number} ({self.status})"


class Bill(models.Model):
    """Immutable tax invoice computed server-side from non-cancelled session orders."""

    STATUS_ISSUED = "issued"
    STATUS_PAID = "paid"
    STATUS_VOID = "void"
    STATUS_CHOICES = [
        (STATUS_ISSUED, "Issued"),
        (STATUS_PAID, "Paid"),
        (STATUS_VOID, "Void"),
    ]

    _IMMUTABLE_FIELDS = (
        "table_session_id",
        "bill_request_id",
        "invoice_number",
        "financial_year",
        "restaurant_name",
        "restaurant_address",
        "restaurant_phone",
        "restaurant_email",
        "gst_number",
        "fssai_number",
        "subtotal_paise",
        "discount_paise",
        "tax_rate_percent",
        "gst_inclusive",
        "cgst_paise",
        "sgst_paise",
        "round_off_paise",
        "total_paise",
    )

    table_session = models.ForeignKey(
        TableSession, on_delete=models.PROTECT, related_name="bills"
    )
    bill_request = models.OneToOneField(
        BillRequest, on_delete=models.SET_NULL, null=True, blank=True, related_name="bill"
    )
    invoice_number = models.CharField(max_length=32, unique=True)
    financial_year = models.CharField(max_length=9)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_ISSUED
    )

    # Restaurant header snapshot at issue time.
    restaurant_name = models.CharField(max_length=200)
    restaurant_address = models.CharField(max_length=300)
    restaurant_phone = models.CharField(max_length=50, blank=True, default="")
    restaurant_email = models.EmailField(blank=True, default="")
    gst_number = models.CharField(max_length=30, blank=True, default="")
    fssai_number = models.CharField(max_length=30, blank=True, default="")

    # Money fields in integer paise.
    subtotal_paise = models.PositiveIntegerField()
    discount_paise = models.PositiveIntegerField(default=0)
    tax_rate_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    gst_inclusive = models.BooleanField(default=False)
    cgst_paise = models.PositiveIntegerField(default=0)
    sgst_paise = models.PositiveIntegerField(default=0)
    round_off_paise = models.IntegerField(default=0)
    total_paise = models.PositiveIntegerField()

    whatsapp_number = models.CharField(max_length=15, blank=True, default="")
    whatsapp_consent = models.BooleanField(default=False)
    whatsapp_opt_out = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(check=Q(total_paise__gt=0), name="bill_total_positive"),
        ]
        indexes = [
            models.Index(fields=["created_at"], name="bill_created_at_idx"),
            models.Index(fields=["status", "created_at"], name="bill_status_created_idx"),
        ]
        verbose_name = "Bill"
        verbose_name_plural = "Bills"

    def save(self, *args, **kwargs):
        if self.pk is not None:
            existing = Bill.objects.filter(pk=self.pk).first()
            if existing is not None:
                for field in self._IMMUTABLE_FIELDS:
                    if getattr(self, field) != getattr(existing, field):
                        raise ValidationError(
                            "Bills are immutable once issued. Issue a credit note for corrections."
                        )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Bills cannot be deleted. Issue a credit note instead.")

    def __str__(self):
        return f"{self.invoice_number} (Table {self.table_session.table.number})"


class BillLine(models.Model):
    """Snapshot of an item line on an issued Bill."""

    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name="lines")
    name = models.CharField(max_length=200)
    unit_price_paise = models.PositiveIntegerField()
    quantity = models.PositiveIntegerField()
    line_total_paise = models.PositiveIntegerField()

    class Meta:
        verbose_name = "Bill line"
        verbose_name_plural = "Bill lines"

    def __str__(self):
        return f"{self.quantity} x {self.name}"


class CreditNote(models.Model):
    """Correction record against an immutable Bill."""

    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, related_name="credit_notes")
    credit_note_number = models.CharField(max_length=32, unique=True)
    amount_paise = models.PositiveIntegerField()
    reason = models.CharField(max_length=255)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(check=Q(amount_paise__gt=0), name="creditnote_amount_positive"),
        ]
        verbose_name = "Credit note"
        verbose_name_plural = "Credit notes"

    def __str__(self):
        return f"{self.credit_note_number} for {self.bill.invoice_number}"


class Payment(models.Model):
    """Payment record for a Bill (Razorpay online or cash/UPI at counter)."""

    METHOD_RAZORPAY = "razorpay"
    METHOD_CASH = "cash"
    METHOD_UPI_COUNTER = "upi_counter"
    METHOD_CHOICES = [
        (METHOD_RAZORPAY, "Razorpay (UPI/Card)"),
        (METHOD_CASH, "Cash at counter"),
        (METHOD_UPI_COUNTER, "UPI at counter"),
    ]

    STATUS_CREATED = "created"
    STATUS_PAID = "paid"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_CREATED, "Created"),
        (STATUS_PAID, "Paid"),
        (STATUS_FAILED, "Failed"),
    ]

    bill = models.ForeignKey(Bill, on_delete=models.PROTECT, related_name="payments")
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    amount_paise = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_CREATED
    )
    gateway_order_id = models.CharField(
        max_length=100, blank=True, default="", db_index=True
    )
    gateway_payment_id = models.CharField(
        max_length=100, blank=True, default="", db_index=True
    )
    gateway_signature = models.CharField(max_length=255, blank=True, default="")
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(check=Q(amount_paise__gt=0), name="payment_amount_positive"),
            UniqueConstraint(
                fields=["bill"],
                condition=Q(status="paid"),
                name="unique_paid_payment_per_bill",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "paid_at"], name="payment_status_paid_idx"),
            models.Index(fields=["method", "status"], name="payment_method_status_idx"),
        ]
        verbose_name = "Payment"
        verbose_name_plural = "Payments"

    def __str__(self):
        return f"Payment #{self.id} ({self.method}, {self.status}) for {self.bill.invoice_number}"


class WhatsAppDelivery(models.Model):
    """Tracks WhatsApp e-bill delivery attempts and webhook statuses."""

    STATUS_QUEUED = "queued"
    STATUS_SENT = "sent"
    STATUS_DELIVERED = "delivered"
    STATUS_READ = "read"
    STATUS_FAILED = "failed"
    STATUS_OPTED_OUT = "opted_out"
    STATUS_CHOICES = [
        (STATUS_QUEUED, "Queued"),
        (STATUS_SENT, "Sent"),
        (STATUS_DELIVERED, "Delivered"),
        (STATUS_READ, "Read"),
        (STATUS_FAILED, "Failed"),
        (STATUS_OPTED_OUT, "Opted out"),
    ]

    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name="deliveries")
    phone_number = models.CharField(max_length=15)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default=STATUS_QUEUED
    )
    provider_message_id = models.CharField(
        max_length=128, blank=True, default="", db_index=True
    )
    attempt_count = models.PositiveSmallIntegerField(default=0)
    last_error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "WhatsApp delivery"
        verbose_name_plural = "WhatsApp deliveries"

    def __str__(self):
        return f"WhatsApp {self.bill.invoice_number} -> {self.phone_number} ({self.status})"


