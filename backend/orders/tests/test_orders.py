from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.test import TestCase, RequestFactory
from rest_framework.test import APIClient

from menu.models import Category, MenuItem
from tables.models import Table, TableSession
from tables.sessions import SESSION_COOKIE_NAME

from ..models import Order

User = get_user_model()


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


class OrderStatusTransitionTests(OrderTestBase):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(
            "kitchen", "kitchen@example.com", "pass12345", is_staff=True
        )
        self.staff_client = APIClient()
        self.staff_client.force_login(self.staff)
        self.order = Order.objects.create(
            table_session=self.session,
            idempotency_key="status-test-key",
            total_paise=24000,
        )

    def test_staff_can_transition_status(self):
        response = self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "preparing"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "preparing")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "preparing")

    def test_staff_can_mark_ready_then_served(self):
        self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "preparing"},
            format="json",
        )
        self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "ready"},
            format="json",
        )
        response = self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "served"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "served")

    def test_customer_cannot_transition_status(self):
        response = self.client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "preparing"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_anonymous_cannot_transition_status(self):
        anonymous = APIClient()
        response = anonymous.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "preparing"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_status_rejected(self):
        response = self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "cooking"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "placed")

    def test_nonexistent_order_404(self):
        response = self.staff_client.post(
            "/api/v1/orders/999999/status/",
            {"status": "preparing"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_invalid_transition_rejected(self):
        # Cannot jump from placed directly to served.
        response = self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "served"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        # Cannot transition out of cancelled.
        self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "cancelled", "reason": "Test"},
            format="json",
        )
        after_cancel = self.staff_client.post(
            f"/api/v1/orders/{self.order.id}/status/",
            {"status": "preparing"},
            format="json",
        )
        self.assertEqual(after_cancel.status_code, 400)


class KitchenDashboardTests(OrderTestBase):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(
            "kitchen", "kitchen@example.com", "pass12345", is_staff=True
        )
        self.staff_client = APIClient()
        self.staff_client.force_login(self.staff)
        Order.objects.create(
            table_session=self.session,
            idempotency_key="dashboard-key",
            total_paise=24000,
        )

    def test_staff_can_access_kitchen(self):
        response = self.staff_client.get("/kitchen/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Order #1")
        self.assertContains(response, "₹240")
        self.assertNotContains(response, "₹24000")
        self.assertContains(response, "window.setStatus = setStatus")

    def test_customer_cannot_access_kitchen(self):
        response = self.client.get("/kitchen/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_anonymous_cannot_access_kitchen(self):
        anonymous = APIClient()
        response = anonymous.get("/kitchen/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)


class OrderStreamTests(OrderTestBase):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(
            "kitchen", "kitchen@example.com", "pass12345", is_staff=True
        )
        self.customer = User.objects.create_user(
            "cust", "cust@example.com", "pass12345"
        )
        self.factory = RequestFactory()
        from orders.views import order_stream
        self.order_stream = order_stream
        from django.contrib.auth.models import AnonymousUser
        self.anonymous = AnonymousUser()

    def test_stream_returns_event_stream(self):
        request = self.factory.get("/api/v1/orders/stream/")
        request.user = self.staff
        response = self.order_stream(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/event-stream")

    def test_customer_cannot_access_stream(self):
        request = self.factory.get("/api/v1/orders/stream/")
        request.user = self.customer
        response = self.order_stream(request)
        self.assertEqual(response.status_code, 403)

    def test_anonymous_cannot_access_stream(self):
        request = self.factory.get("/api/v1/orders/stream/")
        request.user = self.anonymous
        response = self.order_stream(request)
        self.assertEqual(response.status_code, 403)

    def test_closed_session_cannot_access_stream(self):
        self.session.close(reason="staff close")
        request = self.factory.get("/api/v1/orders/stream/")
        request.user = self.anonymous
        request.COOKIES[SESSION_COOKIE_NAME] = str(self.session.id)
        response = self.order_stream(request)
        self.assertEqual(response.status_code, 403)


class OperationalPolishTests(OrderTestBase):
    def setUp(self):
        super().setUp()
        self.staff = User.objects.create_user(
            "kitchen", "kitchen@example.com", "pass12345", is_staff=True
        )
        self.staff_client = APIClient()
        self.staff_client.force_login(self.staff)

    def test_order_and_item_notes_saved_and_logged(self):
        res = self.client.post(
            "/api/v1/orders/",
            {
                "note": "Serve starters first",
                "items": [
                    {"menu_item_id": self.paneer.id, "quantity": 1, "note": "Less spicy"}
                ],
            },
            format="json",
            HTTP_IDEMPOTENCY_KEY="note-key-1",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["note"], "Serve starters first")
        self.assertEqual(res.data["items"][0]["note"], "Less spicy")
        self.assertEqual(len(res.data["events"]), 1)
        self.assertEqual(res.data["events"][0]["to_status"], "placed")

    def test_staff_cancel_requires_reason_and_logs_event(self):
        created = self.place(self.lines(), key="cancel-reason-key")
        oid = created.data["id"]
        missing_reason = self.staff_client.post(
            f"/api/v1/orders/{oid}/status/",
            {"status": "cancelled"},
            format="json",
        )
        self.assertEqual(missing_reason.status_code, 400)

        ok = self.staff_client.post(
            f"/api/v1/orders/{oid}/status/",
            {"status": "cancelled", "reason": "Out of paneer"},
            format="json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.data["cancel_reason"], "Out of paneer")
        order = Order.objects.get(pk=oid)
        self.assertEqual(order.events.count(), 2)
        last_ev = order.events.last()
        self.assertEqual(last_ev.actor, self.staff)
        self.assertEqual(last_ev.note, "Out of paneer")

    def test_customer_cancel_only_when_placed(self):
        created = self.place(self.lines(), key="cust-cancel-key")
        oid = created.data["id"]
        res = self.client.post(f"/api/v1/orders/{oid}/cancel/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "cancelled")

        created2 = self.place(self.lines(), key="cust-cancel-key-2")
        oid2 = created2.data["id"]
        self.staff_client.post(
            f"/api/v1/orders/{oid2}/status/", {"status": "preparing"}, format="json"
        )
        res2 = self.client.post(f"/api/v1/orders/{oid2}/cancel/")
        self.assertEqual(res2.status_code, 400)

    def test_waiter_call_and_ack(self):
        res = self.client.post("/api/v1/tables/call-waiter/")
        self.assertEqual(res.status_code, 201)
        alert_id = res.data["id"]

        self.assertEqual(self.client.get("/api/v1/counter/alerts/").status_code, 403)
        list_res = self.staff_client.get("/api/v1/counter/alerts/")
        self.assertEqual(list_res.status_code, 200)
        self.assertEqual(len(list_res.data), 1)

        ack_res = self.staff_client.post(f"/api/v1/counter/alerts/{alert_id}/ack/")
        self.assertEqual(ack_res.status_code, 200)
        self.assertEqual(ack_res.data["status"], "acknowledged")
        self.assertEqual(len(self.staff_client.get("/api/v1/counter/alerts/").data), 0)
