import hashlib
import hmac
import logging

import requests
from django.conf import settings

from .models import Bill

logger = logging.getLogger(__name__)


def build_whatsapp_template_payload(
    bill: Bill, phone_number: str, pdf_url: str
) -> dict:
    """Build Meta WhatsApp Business Cloud API template message payload."""
    to_digits = phone_number.lstrip("+")
    total_rupees = f"Rs. {bill.total_paise / 100:,.2f}"
    return {
        "messaging_product": "whatsapp",
        "to": to_digits,
        "type": "template",
        "template": {
            "name": settings.WHATSAPP_TEMPLATE_NAME,
            "language": {"code": "en"},
            "components": [
                {
                    "type": "header",
                    "parameters": [
                        {
                            "type": "document",
                            "document": {
                                "link": pdf_url,
                                "filename": f"{bill.invoice_number}.pdf",
                            },
                        }
                    ],
                },
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": bill.restaurant_name},
                        {"type": "text", "text": bill.invoice_number},
                        {"type": "text", "text": total_rupees},
                    ],
                },
            ],
        },
    }


def send_whatsapp_message(payload: dict) -> str:
    """Send a WhatsApp template message via Cloud API, or mock in dev/sandbox."""
    token = settings.WHATSAPP_ACCESS_TOKEN
    phone_id = settings.WHATSAPP_PHONE_NUMBER_ID
    if not token or not phone_id:
        logger.info("WhatsApp mock send to %s: %s", payload.get("to"), payload.get("template"))
        return f"mock_wamid_{payload.get('to')}"

    resp = requests.post(
        f"https://graph.facebook.com/v20.0/{phone_id}/messages",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    messages = data.get("messages") or []
    return messages[0].get("id", "") if messages else ""


def verify_whatsapp_webhook_signature(
    raw_body: bytes, signature_header: str, app_secret: str
) -> bool:
    """Verify Meta X-Hub-Signature-256 ('sha256=<hex>')."""
    if not app_secret:
        return True
    if not signature_header.startswith("sha256="):
        return False
    provided = signature_header.split("=", 1)[1]
    expected = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)
