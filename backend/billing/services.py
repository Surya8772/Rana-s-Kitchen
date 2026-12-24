import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP

import requests
from django.conf import settings
from django.core.signing import TimestampSigner
from django.db import IntegrityError, transaction
from django.utils import timezone

from orders.models import Order
from restaurant.models import RestaurantSettings

from .models import Bill, BillLine, BillRequest, InvoiceSequence, Payment

_INDIAN_MOBILE_RE = re.compile(r"^(?:\+?91)?([6-9]\d{9})$")
_EBILL_SIGNER = TimestampSigner(salt="bill-ebill-link")


def normalize_indian_mobile(raw: str) -> str:
    """Validate and normalize an Indian 10-digit mobile number to '+91XXXXXXXXXX'."""
    cleaned = re.sub(r"[\s\-()]+", "", (raw or "").strip())
    match = _INDIAN_MOBILE_RE.match(cleaned)
    if not match:
        raise ValueError("Enter a valid 10-digit Indian mobile number.")
    return f"+91{match.group(1)}"


def make_bill_token(bill_id: int) -> str:
    """Create a signed, expiring token for viewing/downloading a Bill."""
    return _EBILL_SIGNER.sign(str(bill_id))


def verify_bill_token(token: str, max_age: int | None = None) -> int:
    """Verify a signed e-bill token and return the bill ID."""
    age = max_age if max_age is not None else settings.EBILL_LINK_EXPIRY_SECONDS
    raw_id = _EBILL_SIGNER.unsign(token, max_age=age)
    return int(raw_id)


def get_financial_year(dt=None) -> str:
    """Return Indian financial year string (April-March), e.g. '2026-27'."""
    now_ist = timezone.localtime(dt or timezone.now())
    start_year = now_ist.year if now_ist.month >= 4 else now_ist.year - 1
    return f"{start_year}-{(start_year + 1) % 100:02d}"


def _round_half_up_int(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def compute_bill_totals(
    subtotal_paise: int,
    discount_paise: int,
    tax_rate_percent: Decimal,
    gst_inclusive: bool,
) -> dict[str, int]:
    """Compute tax, CGST/SGST split, round-off, and total in integer paise."""
    taxable = max(0, subtotal_paise - discount_paise)
    rate = Decimal(tax_rate_percent or 0)

    if rate <= 0 or taxable == 0:
        tax_total = 0
        total_before_round = taxable
    elif gst_inclusive:
        # taxable already includes GST: base = taxable * 100 / (100 + rate)
        base = _round_half_up_int(Decimal(taxable) * Decimal(100) / (Decimal(100) + rate))
        tax_total = taxable - base
        total_before_round = taxable
    else:
        tax_total = _round_half_up_int(Decimal(taxable) * rate / Decimal(100))
        total_before_round = taxable + tax_total

    cgst_paise = tax_total // 2
    sgst_paise = tax_total - cgst_paise

    # Round total to nearest rupee (100 paise), half-up.
    rounded_total = ((total_before_round + 50) // 100) * 100
    round_off_paise = rounded_total - total_before_round

    return {
        "subtotal_paise": subtotal_paise,
        "discount_paise": discount_paise,
        "cgst_paise": cgst_paise,
        "sgst_paise": sgst_paise,
        "round_off_paise": round_off_paise,
        "total_paise": rounded_total,
    }


def next_invoice_number(financial_year: str) -> str:
    """Assign a gapless sequential invoice number using row-level locking."""
    try:
        with transaction.atomic():
            InvoiceSequence.objects.get_or_create(financial_year=financial_year)
    except IntegrityError:
        pass
    seq = InvoiceSequence.objects.select_for_update().get(financial_year=financial_year)
    seq.last_number += 1
    seq.save(update_fields=["last_number"])
    return f"RK-{financial_year}-{seq.last_number:04d}"


def generate_bill_for_session(session, discount_paise: int = 0) -> Bill:
    """Compute and issue an immutable Bill for all non-cancelled orders in session."""
    with transaction.atomic():
        existing = (
            Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .prefetch_related("lines")
            .first()
        )
        if existing is not None:
            return existing

        orders = (
            session.orders.exclude(status=Order.STATUS_CANCELLED)
            .prefetch_related("items")
            .order_by("created_at", "id")
        )
        grouped: dict[tuple[str, int], int] = {}
        for order in orders:
            for item in order.items.all():
                key = (item.name, item.price_paise)
                grouped[key] = grouped.get(key, 0) + item.quantity

        if not grouped:
            raise ValueError("Cannot generate a bill with no non-cancelled items.")

        subtotal = sum(price * qty for (_, price), qty in grouped.items())
        if discount_paise == 0:
            from offers.services import best_offer_discount_for_session

            discount_paise, _ = best_offer_discount_for_session(session)

        settings_obj = RestaurantSettings.load()
        tax_rate = (
            settings_obj.gst_rate_percent
            if settings_obj and settings_obj.gst_rate_percent is not None
            else Decimal("10.00")
        )
        gst_inclusive = bool(settings_obj.gst_inclusive) if settings_obj else False

        totals = compute_bill_totals(
            subtotal_paise=subtotal,
            discount_paise=discount_paise,
            tax_rate_percent=tax_rate,
            gst_inclusive=gst_inclusive,
        )

        fy = get_financial_year()
        invoice_number = next_invoice_number(fy)

        open_req = (
            BillRequest.objects.filter(
                table_session=session, status=BillRequest.STATUS_OPEN
            )
            .order_by("-created_at")
            .first()
        )

        bill = Bill.objects.create(
            table_session=session,
            bill_request=open_req,
            invoice_number=invoice_number,
            financial_year=fy,
            restaurant_name=settings_obj.name if settings_obj else "RANA's Kitchen",
            restaurant_address=(
                settings_obj.address if settings_obj else "Okni, Hazaribagh, Jharkhand"
            ),
            restaurant_phone=(settings_obj.phone or "") if settings_obj else "",
            restaurant_email=(settings_obj.email or "") if settings_obj else "",
            gst_number=(settings_obj.gst_number or "") if settings_obj else "",
            fssai_number=(settings_obj.fssai_number or "") if settings_obj else "",
            subtotal_paise=totals["subtotal_paise"],
            discount_paise=totals["discount_paise"],
            tax_rate_percent=tax_rate,
            gst_inclusive=gst_inclusive,
            cgst_paise=totals["cgst_paise"],
            sgst_paise=totals["sgst_paise"],
            round_off_paise=totals["round_off_paise"],
            total_paise=totals["total_paise"],
            whatsapp_number=open_req.whatsapp_number if open_req else "",
            whatsapp_consent=open_req.whatsapp_consent if open_req else False,
        )

        BillLine.objects.bulk_create(
            [
                BillLine(
                    bill=bill,
                    name=name,
                    unit_price_paise=unit_price,
                    quantity=qty,
                    line_total_paise=unit_price * qty,
                )
                for (name, unit_price), qty in grouped.items()
            ]
        )

        BillRequest.objects.filter(
            table_session=session, status=BillRequest.STATUS_OPEN
        ).update(status=BillRequest.STATUS_FULFILLED)

        return bill


def verify_razorpay_webhook_signature(
    raw_body: bytes, signature: str, secret: str
) -> bool:
    """Verify Razorpay X-Razorpay-Signature using HMAC-SHA256."""
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def fetch_razorpay_payment(payment_id: str) -> dict:
    """Fetch authoritative payment status and amount from Razorpay API."""
    resp = requests.get(
        f"https://api.razorpay.com/v1/payments/{payment_id}",
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def create_razorpay_order(bill: Bill) -> Payment:
    """Create a Razorpay order for an issued Bill and record a pending Payment."""
    if bill.status != Bill.STATUS_ISSUED:
        raise ValueError("Bill is already paid or void.")
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        raise ValueError("Razorpay credentials are not configured.")

    resp = requests.post(
        "https://api.razorpay.com/v1/orders",
        auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET),
        json={
            "amount": bill.total_paise,
            "currency": "INR",
            "receipt": bill.invoice_number,
        },
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    return Payment.objects.create(
        bill=bill,
        method=Payment.METHOD_RAZORPAY,
        amount_paise=bill.total_paise,
        status=Payment.STATUS_CREATED,
        gateway_order_id=data["id"],
    )


def settle_bill_payment(
    bill_id: int,
    payment: Payment,
    gateway_payment_id: str = "",
    gateway_signature: str = "",
) -> tuple[Bill, Payment, bool]:
    """Atomically mark a bill paid and close its table session.

    Returns (bill, payment, newly_settled). Idempotent on webhook replay.
    """
    with transaction.atomic():
        bill = Bill.objects.select_for_update().select_related("table_session").get(
            pk=bill_id
        )
        locked_payment = Payment.objects.select_for_update().get(pk=payment.pk)

        if locked_payment.status == Payment.STATUS_PAID and bill.status == Bill.STATUS_PAID:
            return bill, locked_payment, False

        if bill.status != Bill.STATUS_ISSUED:
            raise ValueError("Bill is already paid or void.")

        if locked_payment.amount_paise != bill.total_paise:
            raise ValueError("Payment amount does not match bill total.")

        now = timezone.now()
        locked_payment.status = Payment.STATUS_PAID
        locked_payment.paid_at = now
        if gateway_payment_id:
            locked_payment.gateway_payment_id = gateway_payment_id
        if gateway_signature:
            locked_payment.gateway_signature = gateway_signature
        locked_payment.save(
            update_fields=[
                "status",
                "paid_at",
                "gateway_payment_id",
                "gateway_signature",
                "updated_at",
            ]
        )

        bill.status = Bill.STATUS_PAID
        bill.save(update_fields=["status"])

        bill.table_session.orders.exclude(status=Order.STATUS_CANCELLED).update(
            payment_status=Order.PAYMENT_PAID, paid_at=now
        )
        bill.table_session.close(reason="paid")

        from .tasks import enqueue_ebill_delivery

        transaction.on_commit(lambda: enqueue_ebill_delivery(bill))
        return bill, locked_payment, True


def record_counter_payment(bill: Bill, method: str, user) -> tuple[Bill, Payment]:
    """Record cash or UPI-at-counter payment and settle the bill."""
    if method not in (Payment.METHOD_CASH, Payment.METHOD_UPI_COUNTER):
        raise ValueError("Invalid counter payment method.")
    if bill.status != Bill.STATUS_ISSUED:
        raise ValueError("Bill is already paid or void.")

    with transaction.atomic():
        payment = Payment.objects.create(
            bill=bill,
            method=method,
            amount_paise=bill.total_paise,
            status=Payment.STATUS_CREATED,
            recorded_by=user,
        )
        settled_bill, settled_payment, _ = settle_bill_payment(bill.id, payment)
        return settled_bill, settled_payment

