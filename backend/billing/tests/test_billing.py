from datetime import datetime
from decimal import Decimal
import hashlib
import hmac
import json
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from menu.models import Category, MenuItem
from orders.models import Order, OrderItem
from restaurant.models import RestaurantSettings
from staff.models import StaffProfile
from tables.models import Table, TableSession
from tables.sessions import SESSION_COOKIE_NAME

from ..models import Bill, Payment, WhatsAppDelivery
from ..services import (
    compute_bill_totals,
    generate_bill_for_session,
    get_financial_year,
    make_bill_token,
)

User = get_user_model()


class BillingMathTests(TestCase):
    def test_exclusive_gst_and_round_off(self):
        # 10100 paise (Rs 101) + 5% GST = 505 paise -> CGST 252, SGST 253
        # total_before_round = 10605 -> rounds to 10600 (round_off = -5)
        res = compute_bill_totals(
            subtotal_paise=10100,
            discount_paise=0,
            tax_rate_percent=Decimal("5.00"),
            gst_inclusive=False,
        )
        self.assertEqual(res["cgst_paise"] + res["sgst_paise"], 505)
        self.assertEqual(res["round_off_paise"], -5)
        self.assertEqual(res["total_paise"], 10600)

    def test_inclusive_gst(self):
        # 10500 paise inclusive of 5% GST -> base 10000, tax 500 (250 + 250)
        res = compute_bill_totals(
            subtotal_paise=10500,
            discount_paise=0,
            tax_rate_percent=Decimal("5.00"),
            gst_inclusive=True,
        )
        self.assertEqual(res["cgst_paise"], 250)
        self.assertEqual(res["sgst_paise"], 250)
        self.assertEqual(res["round_off_paise"], 0)
        self.assertEqual(res["total_paise"], 10500)

    def test_financial_year_april_to_march(self):
        ist = ZoneInfo("Asia/Kolkata")
        self.assertEqual(get_financial_year(datetime(2026, 3, 31, 23, 0, tzinfo=ist)), "2025-26")
        self.assertEqual(get_financial_year(datetime(2026, 4, 1, 0, 5, tzinfo=ist)), "2026-27")


class BillingFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        RestaurantSettings.objects.create(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
            gst_rate_percent=Decimal("5.00"),
            gst_inclusive=False,
        )
        self.cat = Category.objects.create(name="Mains", slug="mains")
        self.item = MenuItem.objects.create(
            category=self.cat, name="Dal Tadka", slug="dal-tadka", price_paise=13000
        )
        self.table = Table.objects.create(number=1)
        self.session = TableSession.objects.create(table=self.table)
        self.client = APIClient()
        self.client.cookies[SESSION_COOKIE_NAME] = str(self.session.id)

        self.staff = User.objects.create_user("counter", "c@example.com", "pass12345", is_staff=True)
        StaffProfile.objects.create(user=self.staff, role=StaffProfile.ROLE_CASHIER, must_change_password=False)
        self.staff_client = APIClient()
        self.staff_client.force_login(self.staff)

    def _place_order(self, key="k1"):
        return self.client.post(
            "/api/v1/orders/",
            {"items": [{"menu_item_id": self.item.id, "quantity": 2}]},
            format="json",
            HTTP_IDEMPOTENCY_KEY=key,
        )

    def test_request_bill_blocks_ordering_until_reopened(self):
        self._place_order("k1")
        res = self.client.post("/api/v1/bills/request/")
        self.assertEqual(res.status_code, 201)

        # Idempotent repeat returns 200
        res2 = self.client.post("/api/v1/bills/request/")
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res.data["id"], res2.data["id"])

        # Ordering is now blocked
        blocked = self._place_order("k2")
        self.assertEqual(blocked.status_code, 400)

        # Counter reopens ordering
        reopen = self.staff_client.post(f"/api/v1/counter/sessions/{self.session.id}/reopen/")
        self.assertEqual(reopen.status_code, 200)
        allowed = self._place_order("k3")
        self.assertEqual(allowed.status_code, 201)

    def test_generate_bill_sequential_invoice_and_immutability(self):
        self._place_order("k1")
        gen1 = self.staff_client.post(
            "/api/v1/counter/bills/generate/",
            {"session_id": self.session.id},
            format="json",
        )
        self.assertEqual(gen1.status_code, 201)
        self.assertTrue(gen1.data["invoice_number"].endswith("-0001"))
        self.assertEqual(gen1.data["subtotal_paise"], 26000)
        self.assertEqual(gen1.data["cgst_paise"] + gen1.data["sgst_paise"], 1300)
        self.assertEqual(gen1.data["total_paise"], 27300)

        # Second table gets -0002 (gapless)
        t2 = Table.objects.create(number=2)
        s2 = TableSession.objects.create(table=t2)
        o2 = Order.objects.create(table_session=s2, idempotency_key="t2k1", total_paise=13000)
        OrderItem.objects.create(order=o2, menu_item=self.item, name="Dal Tadka", price_paise=13000, quantity=1)
        b2 = generate_bill_for_session(s2)
        self.assertTrue(b2.invoice_number.endswith("-0002"))

        # Bill is immutable
        bill = Bill.objects.get(pk=gen1.data["id"])
        bill.total_paise = 100
        with self.assertRaises(ValidationError):
            bill.save()
        with self.assertRaises(ValidationError):
            bill.delete()

        # Cross-table isolation on bill detail
        other_client = APIClient()
        other_client.cookies[SESSION_COOKIE_NAME] = str(s2.id)
        self.assertEqual(other_client.get(f"/api/v1/bills/{bill.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/bills/{bill.id}/").status_code, 200)


@override_settings(RAZORPAY_WEBHOOK_SECRET="whsec_test_secret", RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="")
class PaymentTests(TestCase):
    def setUp(self):
        cache.clear()
        RestaurantSettings.objects.create(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
            gst_rate_percent=Decimal("10.00"),
            gst_inclusive=False,
        )
        cat = Category.objects.create(name="Mains", slug="mains")
        item = MenuItem.objects.create(
            category=cat, name="Paneer Butter Masala", slug="pbm", price_paise=20000
        )
        self.table = Table.objects.create(number=1)
        self.session = TableSession.objects.create(table=self.table)
        order = Order.objects.create(
            table_session=self.session, idempotency_key="pay-k1", total_paise=20000
        )
        OrderItem.objects.create(
            order=order, menu_item=item, name="Paneer Butter Masala", price_paise=20000, quantity=1
        )
        self.bill = generate_bill_for_session(self.session)
        self.payment = Payment.objects.create(
            bill=self.bill,
            method=Payment.METHOD_RAZORPAY,
            amount_paise=self.bill.total_paise,
            gateway_order_id="order_rzp_123",
        )
        self.anon = APIClient()
        self.staff = User.objects.create_user("cashier", "c@example.com", "pass12345", is_staff=True)
        StaffProfile.objects.create(user=self.staff, role=StaffProfile.ROLE_CASHIER, must_change_password=False)
        self.staff_client = APIClient()
        self.staff_client.force_login(self.staff)

    def _sign(self, body: bytes) -> str:
        return hmac.new(b"whsec_test_secret", body, hashlib.sha256).hexdigest()

    def test_webhook_rejects_invalid_signature(self):
        body = json.dumps({"event": "payment.captured"}).encode("utf-8")
        res = self.anon.post(
            "/api/v1/payments/razorpay/webhook/",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE="bad_sig",
        )
        self.assertEqual(res.status_code, 403)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, Bill.STATUS_ISSUED)

    def test_webhook_rejects_amount_mismatch(self):
        body = json.dumps(
            {
                "event": "payment.captured",
                "payload": {
                    "payment": {
                        "entity": {
                            "id": "pay_rzp_1",
                            "order_id": "order_rzp_123",
                            "amount": self.bill.total_paise - 100,
                            "currency": "INR",
                        }
                    }
                },
            }
        ).encode("utf-8")
        res = self.anon.post(
            "/api/v1/payments/razorpay/webhook/",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=self._sign(body),
        )
        self.assertEqual(res.status_code, 400)
        self.bill.refresh_from_db()
        self.assertEqual(self.bill.status, Bill.STATUS_ISSUED)

    def test_webhook_settles_bill_closes_session_and_is_replay_safe(self):
        body = json.dumps(
            {
                "event": "payment.captured",
                "payload": {
                    "payment": {
                        "entity": {
                            "id": "pay_rzp_1",
                            "order_id": "order_rzp_123",
                            "amount": self.bill.total_paise,
                            "currency": "INR",
                        }
                    }
                },
            }
        ).encode("utf-8")
        sig = self._sign(body)
        res1 = self.anon.post(
            "/api/v1/payments/razorpay/webhook/",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=sig,
        )
        self.assertEqual(res1.status_code, 200)
        self.bill.refresh_from_db()
        self.session.refresh_from_db()
        self.assertEqual(self.bill.status, Bill.STATUS_PAID)
        self.assertEqual(self.session.status, TableSession.STATUS_CLOSED)

        # Replay same webhook -> idempotent 200
        res2 = self.anon.post(
            "/api/v1/payments/razorpay/webhook/",
            data=body,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=sig,
        )
        self.assertEqual(res2.status_code, 200)

        # Double-pay via counter is rejected
        double = self.staff_client.post(
            f"/api/v1/counter/bills/{self.bill.id}/pay/",
            {"method": "cash"},
            format="json",
        )
        self.assertEqual(double.status_code, 400)

    def test_counter_payment_closes_session_and_requires_staff(self):
        self.assertEqual(
            self.anon.post(
                f"/api/v1/counter/bills/{self.bill.id}/pay/",
                {"method": "cash"},
                format="json",
            ).status_code,
            403,
        )
        res = self.staff_client.post(
            f"/api/v1/counter/bills/{self.bill.id}/pay/",
            {"method": "upi_counter"},
            format="json",
        )
        self.assertEqual(res.status_code, 200)
        self.bill.refresh_from_db()
        self.session.refresh_from_db()
        self.assertEqual(self.bill.status, Bill.STATUS_PAID)
        self.assertEqual(self.session.status, TableSession.STATUS_CLOSED)


class WhatsAppAndPDFTests(TestCase):
    def setUp(self):
        cache.clear()
        RestaurantSettings.objects.create(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
            gst_rate_percent=Decimal("10.00"),
            gst_inclusive=False,
        )
        cat = Category.objects.create(name="Mains", slug="mains")
        item = MenuItem.objects.create(
            category=cat, name="Dal Tadka", slug="dal-tadka", price_paise=13000
        )
        self.table = Table.objects.create(number=1)
        self.session = TableSession.objects.create(table=self.table)
        self.order = Order.objects.create(
            table_session=self.session, idempotency_key="wa-k1", total_paise=13000
        )
        OrderItem.objects.create(
            order=self.order, menu_item=item, name="Dal Tadka", price_paise=13000, quantity=1
        )
        self.client = APIClient()
        self.client.cookies[SESSION_COOKIE_NAME] = str(self.session.id)
        self.staff = User.objects.create_user("counter", "c@example.com", "pass12345", is_staff=True)
        StaffProfile.objects.create(user=self.staff, role=StaffProfile.ROLE_CASHIER, must_change_password=False)
        self.staff_client = APIClient()
        self.staff_client.force_login(self.staff)

    def test_consent_and_indian_mobile_validation(self):
        no_consent = self.client.post(
            "/api/v1/bills/request/",
            {"whatsapp_number": "9876543210", "whatsapp_consent": False},
            format="json",
        )
        self.assertEqual(no_consent.status_code, 400)

        bad_num = self.client.post(
            "/api/v1/bills/request/",
            {"whatsapp_number": "12345", "whatsapp_consent": True},
            format="json",
        )
        self.assertEqual(bad_num.status_code, 400)

        ok = self.client.post(
            "/api/v1/bills/request/",
            {"whatsapp_number": "9876543210", "whatsapp_consent": True},
            format="json",
        )
        self.assertEqual(ok.status_code, 201)
        self.assertEqual(ok.data["whatsapp_number"], "+919876543210")
        self.assertTrue(ok.data["whatsapp_consent"])

    def test_template_payload_and_pdf_link_and_expiry(self):
        from ..whatsapp import build_whatsapp_template_payload

        bill = generate_bill_for_session(self.session)
        payload = build_whatsapp_template_payload(bill, "+919876543210", "https://x.test/bill.pdf")
        self.assertEqual(payload["type"], "template")
        self.assertEqual(payload["to"], "919876543210")
        self.assertEqual(payload["template"]["components"][0]["type"], "header")
        self.assertEqual(
            payload["template"]["components"][1]["parameters"][1]["text"],
            bill.invoice_number,
        )

        token = make_bill_token(bill.id)
        pdf_res = self.client.get(f"/api/v1/bills/public/{token}/?download=1")
        self.assertEqual(pdf_res.status_code, 200)
        self.assertEqual(pdf_res["Content-Type"], "application/pdf")
        self.assertTrue(pdf_res.content.startswith(b"%PDF"))

        with override_settings(EBILL_LINK_EXPIRY_SECONDS=-1):
            expired_res = self.client.get(f"/api/v1/bills/public/{token}/?download=1")
            self.assertEqual(expired_res.status_code, 410)

    def test_delivery_retry_on_failure_and_opt_out(self):
        from unittest.mock import patch
        from ..tasks import deliver_whatsapp_ebill_job

        bill = generate_bill_for_session(self.session)
        bill.whatsapp_number = "+919876543210"
        bill.whatsapp_consent = True
        bill.save(update_fields=["whatsapp_number", "whatsapp_consent"])

        delivery = WhatsAppDelivery.objects.create(bill=bill, phone_number=bill.whatsapp_number)
        with (
            patch("billing.tasks.send_whatsapp_message", side_effect=RuntimeError("timeout")),
            self.assertRaises(RuntimeError),
        ):
            deliver_whatsapp_ebill_job(delivery.id)

        delivery.refresh_from_db()
        self.assertEqual(delivery.status, WhatsAppDelivery.STATUS_FAILED)
        self.assertEqual(delivery.attempt_count, 1)
        self.assertIn("timeout", delivery.last_error)

        # Opt-out blocks counter resend
        token = make_bill_token(bill.id)
        opt_res = self.client.post("/api/v1/bills/opt-out/", {"token": token}, format="json")
        self.assertEqual(opt_res.status_code, 200)
        resend = self.staff_client.post(f"/api/v1/counter/bills/{bill.id}/resend-whatsapp/")
        self.assertEqual(resend.status_code, 400)
