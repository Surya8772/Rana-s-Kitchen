import logging

from django.conf import settings

from .models import WhatsAppDelivery
from .services import make_bill_token
from .whatsapp import build_whatsapp_template_payload, send_whatsapp_message

logger = logging.getLogger(__name__)


def deliver_whatsapp_ebill_job(delivery_id: int) -> None:
    """RQ worker task: send the WhatsApp e-bill template with PDF attached."""
    delivery = WhatsAppDelivery.objects.select_related("bill").get(pk=delivery_id)
    bill = delivery.bill

    if bill.whatsapp_opt_out:
        delivery.status = WhatsAppDelivery.STATUS_OPTED_OUT
        delivery.save(update_fields=["status", "updated_at"])
        return

    token = make_bill_token(bill.id)
    pdf_url = f"{settings.SITE_URL}/api/v1/bills/public/{token}/?download=1"
    payload = build_whatsapp_template_payload(bill, delivery.phone_number, pdf_url)

    delivery.attempt_count += 1
    try:
        msg_id = send_whatsapp_message(payload)
        delivery.status = WhatsAppDelivery.STATUS_SENT
        delivery.provider_message_id = msg_id
        delivery.last_error = ""
        delivery.save(
            update_fields=[
                "attempt_count",
                "status",
                "provider_message_id",
                "last_error",
                "updated_at",
            ]
        )
    except Exception as exc:
        delivery.status = WhatsAppDelivery.STATUS_FAILED
        delivery.last_error = str(exc)[:500]
        delivery.save(
            update_fields=["attempt_count", "status", "last_error", "updated_at"]
        )
        raise


def enqueue_ebill_delivery(bill) -> WhatsAppDelivery | None:
    """Create a WhatsAppDelivery row and enqueue it to RQ with exponential backoff."""
    if not (bill.whatsapp_consent and bill.whatsapp_number) or bill.whatsapp_opt_out:
        return None

    delivery = WhatsAppDelivery.objects.create(
        bill=bill,
        phone_number=bill.whatsapp_number,
        status=WhatsAppDelivery.STATUS_QUEUED,
    )

    try:
        import redis
        from rq import Queue, Retry

        conn = redis.from_url(settings.REDIS_URL)
        q = Queue("default", connection=conn, default_timeout=60)
        q.enqueue(
            deliver_whatsapp_ebill_job,
            delivery.id,
            retry=Retry(max=3, interval=[10, 60, 300]),
        )
    except Exception as exc:  # noqa: BLE001
        # Fallback when Redis/RQ is not running in local dev/tests.
        logger.warning("RQ unavailable (%s); running e-bill delivery inline.", exc)
        try:
            deliver_whatsapp_ebill_job(delivery.id)
        except Exception:
            logger.exception("Inline e-bill delivery failed")

    return delivery
