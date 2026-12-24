from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from billing.services import generate_bill_for_session
from menu.models import Category, MenuItem
from orders.models import Order, OrderItem
from restaurant.models import RestaurantSettings
from staff.models import StaffProfile
from tables.models import Table, TableSession

from ..models import Banner, Offer

User = get_user_model()


class OfferAndBannerTests(TestCase):
    def setUp(self):
        RestaurantSettings.objects.create(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
            gst_rate_percent=Decimal("10.00"),
        )
        self.owner = User.objects.create_user("owner", "o@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.owner, role=StaffProfile.ROLE_OWNER, must_change_password=False)
        self.cashier = User.objects.create_user("cashier", "c@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.cashier, role=StaffProfile.ROLE_CASHIER, must_change_password=False)

        self.owner_client = APIClient()
        self.owner_client.force_login(self.owner)
        self.cashier_client = APIClient()
        self.cashier_client.force_login(self.cashier)

        self.cat = Category.objects.create(name="North Indian", slug="north-indian")
        self.item = MenuItem.objects.create(
            category=self.cat, name="Paneer Butter Masala", slug="pbm", price_paise=22000
        )

    def test_banner_scheduling_states_and_priority(self):
        now = timezone.now()
        Banner.objects.create(
            title="Draft", starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1), is_active=False
        )
        Banner.objects.create(
            title="Scheduled", starts_at=now + timedelta(hours=2), ends_at=now + timedelta(hours=5), is_active=True
        )
        Banner.objects.create(
            title="Expired", starts_at=now - timedelta(hours=5), ends_at=now - timedelta(hours=1), is_active=True
        )
        Banner.objects.create(
            title="Live Low", priority=1, starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1), is_active=True
        )
        Banner.objects.create(
            title="Live High", priority=10, starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=1), is_active=True
        )

        self.assertEqual(self.cashier_client.get("/api/v1/admin/banners/").status_code, 403)
        res = self.owner_client.get("/api/v1/banners/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([b["title"] for b in res.data], ["Live High", "Live Low"])

    def test_offer_paise_math_and_expired_offer_never_applies(self):
        now = timezone.now()
        # Expired 50% offer must never apply
        Offer.objects.create(
            name="Expired 50%",
            discount_type=Offer.TYPE_PERCENT,
            discount_value=50,
            valid_from=now - timedelta(days=2),
            valid_until=now - timedelta(days=1),
            is_active=True,
        )
        # Valid 10% offer on min order Rs 200
        Offer.objects.create(
            name="10% Off",
            discount_type=Offer.TYPE_PERCENT,
            discount_value=10,
            min_order_paise=20000,
            valid_from=now - timedelta(hours=1),
            valid_until=now + timedelta(hours=1),
            is_active=True,
        )
        # Banner without offer never changes price
        Banner.objects.create(
            title="No-offer Banner",
            starts_at=now - timedelta(hours=1),
            ends_at=now + timedelta(hours=1),
            is_active=True,
        )

        table = Table.objects.create(number=1)
        session = TableSession.objects.create(table=table)
        order = Order.objects.create(table_session=session, idempotency_key="off-k1", total_paise=22000)
        OrderItem.objects.create(order=order, menu_item=self.item, name="Paneer Butter Masala", price_paise=22000, quantity=1)

        bill = generate_bill_for_session(session)
        # 10% of 22000 = 2200 paise (expired 50% ignored)
        self.assertEqual(bill.discount_paise, 2200)
        # taxable = 19800, 10% GST = 1980 -> total = 21780 -> rounds to 21800
        self.assertEqual(bill.total_paise, 21800)
