from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from menu.models import Category, MenuItem
from tables.models import Table, TableSession
from tables.sessions import SESSION_COOKIE_NAME

from ..models import Order


class OrderTestBase(TestCase):
    def setUp(self):
        cache.clear()  # reset DRF throttle counters between tests
        self.category = Category.objects.create(name="Starters", slug="starters")
        self.paneer = MenuItem.objects.create(
            category=self.category,
            name="Paneer Tikka",
            slug="paneer-tikka",
            price_paise=24000,
        )
        self.naan = MenuItem.objects.create(
            category=self.category,
            name="Butter Naan",
            slug="butter-naan",
            price_paise=4500,
        )
        self.table = Table.objects.create(number=1)
        self.session = TableSession.objects.create(table=self.table)
        self.client = APIClient()
        self.client.cookies[SESSION_COOKIE_NAME] = str(self.session.id)

    def place(self, items, key="order-key-1"):
        return self.client.post(
            "/api/v1/orders/",
            {"items": items},
            format="json",
            HTTP_IDEMPOTENCY_KEY=key,
        )

    def lines(self):
        return [
            {"menu_item_id": self.paneer.id, "quantity": 2},
            {"menu_item_id": self.naan.id, "quantity": 3},
        ]


class OrderCreateTests(OrderTestBase):
    def test_creates_order_priced_by_server(self):
        response = self.place(self.lines())
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total_paise"], 24000 * 2 + 4500 * 3)
        self.assertEqual(response.data["item_count"], 5)
        self.assertEqual(response.data["table_number"], 1)
        self.assertEqual(response.data["status"], "placed")

        order = Order.objects.get(pk=response.data["id"])
        self.assertEqual(order.table_session, self.session)
        snap = {item.name: item for item in order.items.all()}
        self.assertEqual(snap["Paneer Tikka"].price_paise, 24000)
        self.assertEqual(snap["Paneer Tikka"].quantity, 2)
        self.assertEqual(snap["Butter Naan"].quantity, 3)

    def test_client_supplied_price_is_ignored(self):
        response = self.place(
            [
                {
                    "menu_item_id": self.paneer.id,
                    "quantity": 1,
                    "price_paise": 1,
                    "total_paise": 1,
                }
            ]
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["total_paise"], 24000)

    def test_price_snapshot_survives_menu_price_change(self):
        response = self.place(self.lines())
        MenuItem.objects.filter(pk=self.paneer.pk).update(price_paise=99000)
        order = Order.objects.get(pk=response.data["id"])
        line = order.items.get(name="Paneer Tikka")
        self.assertEqual(line.price_paise, 24000)
        self.assertEqual(order.total_paise, 24000 * 2 + 4500 * 3)

    def test_duplicate_lines_are_merged(self):
        response = self.place(
            [
                {"menu_item_id": self.paneer.id, "quantity": 2},
                {"menu_item_id": self.paneer.id, "quantity": 3},
            ]
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data["items"]), 1)
        self.assertEqual(response.data["items"][0]["quantity"], 5)
        self.assertEqual(response.data["total_paise"], 24000 * 5)

    def test_same_idempotency_key_returns_same_order(self):
        first = self.place(self.lines(), key="retry-me")
        second = self.place(self.lines(), key="retry-me")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(Order.objects.count(), 1)

    def test_different_keys_create_different_orders(self):
        self.place(self.lines(), key="one")
        self.place(self.lines(), key="two")
        self.assertEqual(Order.objects.count(), 2)

    def test_missing_idempotency_key_rejected(self):
        response = self.client.post(
            "/api/v1/orders/", {"items": self.lines()}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_unavailable_item_rejected(self):
        MenuItem.objects.filter(pk=self.naan.pk).update(is_available=False)
        response = self.place(self.lines())
        self.assertEqual(response.status_code, 400)
        self.assertIn("Butter Naan", response.data["error"])
        self.assertEqual(Order.objects.count(), 0)

    def test_unknown_item_rejected(self):
        response = self.place([{"menu_item_id": 999999, "quantity": 1}])
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_bad_payloads_rejected(self):
        cases = {
            "empty": [],
            "zero quantity": [{"menu_item_id": self.paneer.id, "quantity": 0}],
            "too many": [{"menu_item_id": self.paneer.id, "quantity": 21}],
            "string quantity": [{"menu_item_id": self.paneer.id, "quantity": "2"}],
            "not a list": {"menu_item_id": self.paneer.id},
        }
        for label, items in cases.items():
            with self.subTest(label):
                response = self.place(items)
                self.assertEqual(response.status_code, 400, label)
        self.assertEqual(Order.objects.count(), 0)


class OrderAccessTests(OrderTestBase):
    def test_requires_table_session(self):
        anonymous = APIClient()
        response = anonymous.post(
            "/api/v1/orders/",
            {"items": self.lines()},
            format="json",
            HTTP_IDEMPOTENCY_KEY="no-session",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(anonymous.get("/api/v1/orders/").status_code, 403)

    def test_garbage_cookie_is_rejected_without_server_error(self):
        client = APIClient()
        client.cookies[SESSION_COOKIE_NAME] = "not-a-number"
        self.assertEqual(client.get("/api/v1/orders/").status_code, 403)

    def test_closed_session_cannot_order_or_read(self):
        self.place(self.lines())
        self.session.close(reason="staff close")
        self.assertEqual(self.place(self.lines(), key="k2").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/orders/").status_code, 403)

    def test_list_returns_only_own_orders(self):
        self.place(self.lines(), key="mine")
        other_table = Table.objects.create(number=2)
        other_session = TableSession.objects.create(table=other_table)
        other_client = APIClient()
        other_client.cookies[SESSION_COOKIE_NAME] = str(other_session.id)
        other_client.post(
            "/api/v1/orders/",
            {"items": [{"menu_item_id": self.naan.id, "quantity": 1}]},
            format="json",
            HTTP_IDEMPOTENCY_KEY="theirs",
        )

        mine = self.client.get("/api/v1/orders/")
        self.assertEqual(mine.status_code, 200)
        self.assertEqual(len(mine.data), 1)
        self.assertEqual(mine.data[0]["table_number"], 1)

        theirs = other_client.get("/api/v1/orders/")
        self.assertEqual(len(theirs.data), 1)
        self.assertEqual(theirs.data[0]["table_number"], 2)

    def test_cannot_read_another_tables_order(self):
        created = self.place(self.lines())
        other_table = Table.objects.create(number=3)
        other_session = TableSession.objects.create(table=other_table)
        other_client = APIClient()
        other_client.cookies[SESSION_COOKIE_NAME] = str(other_session.id)

        response = other_client.get(f"/api/v1/orders/{created.data['id']}/")
        self.assertEqual(response.status_code, 404)

        own = self.client.get(f"/api/v1/orders/{created.data['id']}/")
        self.assertEqual(own.status_code, 200)
        self.assertEqual(own.data["id"], created.data["id"])
