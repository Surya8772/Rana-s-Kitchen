from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from restaurant.models import RestaurantSettings
from tables.models import Table

from ..models import StaffProfile

User = get_user_model()


class StaffAuthAndRolesTests(TestCase):
    def setUp(self):
        cache.clear()
        RestaurantSettings.objects.create(
            name="RANA's Kitchen", address="Okni, Hazaribagh, Jharkhand"
        )
        self.owner = User.objects.create_user("owner1", "o@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.owner, role=StaffProfile.ROLE_OWNER, must_change_password=False)

        self.cashier = User.objects.create_user("cashier1", "c@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.cashier, role=StaffProfile.ROLE_CASHIER, must_change_password=True)

        self.kitchen = User.objects.create_user("kitchen1", "k@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.kitchen, role=StaffProfile.ROLE_KITCHEN, must_change_password=False)

    def test_lockout_after_five_failed_logins(self):
        client = APIClient()
        for _ in range(5):
            res = client.post(
                "/api/v1/staff/login/",
                {"username": "kitchen1", "password": "wrong"},
                format="json",
            )
            self.assertEqual(res.status_code, 401)

        locked = client.post(
            "/api/v1/staff/login/",
            {"username": "kitchen1", "password": "StrongPass!123"},
            format="json",
        )
        self.assertEqual(locked.status_code, 429)

    def test_forced_password_change_clears_flag(self):
        client = APIClient()
        login_res = client.post(
            "/api/v1/staff/login/",
            {"username": "cashier1", "password": "StrongPass!123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, 200)
        self.assertTrue(login_res.data["must_change_password"])

        chg = client.post(
            "/api/v1/staff/change-password/",
            {"current_password": "StrongPass!123", "new_password": "NewStrongPass!456"},
            format="json",
        )
        self.assertEqual(chg.status_code, 200)
        self.assertFalse(chg.data["must_change_password"])

    def test_role_permissions_enforced_server_side(self):
        cashier_client = APIClient()
        cashier_client.force_login(self.cashier)
        self.assertEqual(cashier_client.get("/api/v1/admin/settings/").status_code, 403)
        self.assertEqual(cashier_client.get("/api/v1/admin/staff/").status_code, 403)

        kitchen_client = APIClient()
        kitchen_client.force_login(self.kitchen)
        self.assertEqual(kitchen_client.get("/api/v1/admin/settings/").status_code, 403)
        self.assertEqual(
            kitchen_client.post("/api/v1/counter/bills/generate/", {"session_id": 1}, format="json").status_code,
            403,
        )

    def test_owner_settings_and_table_count_and_staff_management(self):
        owner_client = APIClient()
        owner_client.force_login(self.owner)

        patch_res = owner_client.patch(
            "/api/v1/admin/settings/",
            {"table_count": 4, "table_pin_enabled": True, "default_idle_timeout_minutes": 180},
            format="json",
        )
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.data["table_count"], 4)
        self.assertTrue(patch_res.data["table_pin_enabled"])
        self.assertEqual(Table.objects.filter(active=True).count(), 4)

        # Cannot deactivate self
        self_disable = owner_client.patch(
            f"/api/v1/admin/staff/{self.owner.id}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(self_disable.status_code, 400)

        # Create new staff member
        created = owner_client.post(
            "/api/v1/admin/staff/",
            {"username": "newcashier", "password": "TempPass!789", "role": "cashier"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertTrue(created.data["must_change_password"])
        self.assertEqual(created.data["role"], "cashier")


class AnalyticsAndHistoryTests(TestCase):
    def setUp(self):
        from decimal import Decimal
        from billing.services import generate_bill_for_session, record_counter_payment
        from menu.models import Category, MenuItem
        from orders.models import Order, OrderEvent, OrderItem
        from tables.models import TableSession

        cache.clear()
        RestaurantSettings.objects.create(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
            gst_rate_percent=Decimal("10.00"),
        )
        self.owner = User.objects.create_user("owner2", "o2@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.owner, role=StaffProfile.ROLE_OWNER, must_change_password=False)
        self.kitchen = User.objects.create_user("kit2", "k2@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.kitchen, role=StaffProfile.ROLE_KITCHEN, must_change_password=False)

        cat = Category.objects.create(name="North Indian", slug="north-indian")
        item = MenuItem.objects.create(category=cat, name="Dal Tadka", slug="dal-tadka", price_paise=13000)
        table = Table.objects.create(number=1)
        session = TableSession.objects.create(table=table)
        self.order = Order.objects.create(table_session=session, idempotency_key="hist-k1", total_paise=26000)
        OrderItem.objects.create(order=self.order, menu_item=item, name="Dal Tadka", price_paise=13000, quantity=2)
        OrderEvent.objects.create(order=self.order, to_status="placed")

        self.bill = generate_bill_for_session(session)
        record_counter_payment(self.bill, "cash", self.owner)

    def test_analytics_sql_aggregates_and_permissions(self):
        kitchen_client = APIClient()
        kitchen_client.force_login(self.kitchen)
        self.assertEqual(kitchen_client.get("/api/v1/admin/analytics/").status_code, 403)

        owner_client = APIClient()
        owner_client.force_login(self.owner)
        res = owner_client.get("/api/v1/admin/analytics/?period=daily")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["today"]["order_count"], 1)
        self.assertEqual(res.data["today"]["bill_count"], 1)
        self.assertEqual(res.data["today"]["revenue_paise"], self.bill.total_paise)
        self.assertEqual(res.data["top_items"][0]["name"], "Dal Tadka")
        self.assertEqual(res.data["payment_split"][0]["method"], "cash")

    def test_history_filters_drilldown_and_csv_export(self):
        owner_client = APIClient()
        owner_client.force_login(self.owner)

        bills = owner_client.get(f"/api/v1/admin/history/bills/?q={self.bill.invoice_number}")
        self.assertEqual(bills.status_code, 200)
        self.assertEqual(bills.data["count"], 1)

        order_detail = owner_client.get(f"/api/v1/admin/history/orders/{self.order.id}/")
        self.assertEqual(order_detail.status_code, 200)
        self.assertEqual(len(order_detail.data["events"]), 1)

        csv_res = owner_client.get("/api/v1/admin/history/payments/?export=csv")
        self.assertEqual(csv_res.status_code, 200)
        self.assertEqual(csv_res["Content-Type"], "text/csv")
        self.assertIn(self.bill.invoice_number, csv_res.content.decode("utf-8"))

