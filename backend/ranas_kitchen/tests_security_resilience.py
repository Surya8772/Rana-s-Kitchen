from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from rest_framework.test import APIClient

from billing.models import Bill, Payment
from billing.services import generate_bill_for_session, record_counter_payment
from menu.models import Category, MenuItem
from orders.models import Order
from restaurant.models import RestaurantSettings
from staff.models import StaffProfile
from tables.models import Table, TableSession
from tables.sessions import SESSION_COOKIE_NAME

User = get_user_model()


class SecurityAndResilienceTests(TestCase):
    def setUp(self):
        cache.clear()
        RestaurantSettings.objects.create(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
            gst_rate_percent=Decimal("10.00"),
        )
        self.owner = User.objects.create_user("owner", "o@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.owner, role=StaffProfile.ROLE_OWNER, must_change_password=False)
        self.owner_client = APIClient()
        self.owner_client.force_login(self.owner)

        self.cat = Category.objects.create(name="Mains", slug="mains")
        self.item = MenuItem.objects.create(
            category=self.cat, name="Dal Tadka", slug="dal-tadka", price_paise=13000
        )

    def test_security_headers_present(self):
        res = self.client.get("/api/v1/menu/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Content-Security-Policy", res.headers)
        self.assertEqual(res.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(res.headers.get("Referrer-Policy"), "same-origin")
        self.assertIn("Permissions-Policy", res.headers)

    def test_upload_rejects_disguised_non_image(self):
        bad_file = SimpleUploadedFile("evil.png", b"not-an-image-payload", content_type="image/png")
        res = self.owner_client.post(
            f"/api/v1/admin/menu/items/{self.item.id}/image/",
            {"image": bad_file},
            format="multipart",
        )
        self.assertEqual(res.status_code, 400)

    def test_redis_outage_does_not_lose_payment_or_bill(self):
        table = Table.objects.create(number=1)
        session = TableSession.objects.create(table=table)
        c = APIClient()
        c.cookies[SESSION_COOKIE_NAME] = str(session.id)
        c.post(
            "/api/v1/orders/",
            {"items": [{"menu_item_id": self.item.id, "quantity": 1}]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="resilience-k1",
        )
        c.post(
            "/api/v1/bills/request/",
            {"whatsapp_number": "9876543210", "whatsapp_consent": True},
            format="json",
        )
        bill = generate_bill_for_session(session)

        fake_redis = MagicMock()
        fake_redis.from_url.side_effect = ConnectionError("Redis down")
        with patch.dict("sys.modules", {"redis": fake_redis}):
            settled_bill, payment = record_counter_payment(bill, Payment.METHOD_CASH, self.owner)

        self.assertEqual(settled_bill.status, Bill.STATUS_PAID)
        self.assertEqual(payment.status, Payment.STATUS_PAID)

    def test_burst_load_8_tables_24_orders(self):
        tables = [Table.objects.create(number=n) for n in range(1, 9)]
        sessions = [TableSession.objects.create(table=t) for t in tables]

        for idx, session in enumerate(sessions):
            client = APIClient()
            client.cookies[SESSION_COOKIE_NAME] = str(session.id)
            for round_no in range(3):
                res = client.post(
                    "/api/v1/orders/",
                    {"items": [{"menu_item_id": self.item.id, "quantity": 1}]},
                    format="json",
                    HTTP_IDEMPOTENCY_KEY=f"t{idx}-r{round_no}",
                )
                self.assertEqual(res.status_code, 201)

        self.assertEqual(Order.objects.count(), 24)
