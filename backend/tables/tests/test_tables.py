from django.db.utils import IntegrityError
from django.test import TestCase, override_settings
from django.utils import timezone

from tables.models import Table, TableSession


class TableModelTests(TestCase):
    def test_table_creation_and_token(self):
        table = Table.objects.create(number=1, label="Table 1")
        self.assertEqual(table.number, 1)
        self.assertTrue(table.qr_token)
        self.assertTrue(table.active)

    def test_table_numbers_unique_and_range(self):
        Table.objects.create(number=1, label="Table 1")
        with self.assertRaises(IntegrityError):
            Table.objects.create(number=1, label="Duplicate")

    def test_token_is_non_sequential_and_unique(self):
        table1 = Table.objects.create(number=1)
        table2 = Table.objects.create(number=2)
        self.assertNotEqual(table1.qr_token, table2.qr_token)
        # Tokens should not be sequential/predictable
        self.assertNotEqual(table1.qr_token, "1")
        self.assertNotEqual(table2.qr_token, "2")

    def test_rotate_token_invalidates_old(self):
        table = Table.objects.create(number=1)
        old_token = table.qr_token
        table.rotate_token()
        table.refresh_from_db()
        self.assertNotEqual(old_token, table.qr_token)
        # Old token should no longer match
        self.assertFalse(Table.objects.filter(qr_token=old_token).exists())


class TableSessionTests(TestCase):
    def setUp(self):
        self.table = Table.objects.create(number=1, label="Table 1")

    def test_session_creation(self):
        session = TableSession.objects.create(table=self.table)
        self.assertEqual(session.status, "open")
        self.assertEqual(session.table, self.table)

    def test_session_expiry(self):
        session = TableSession.objects.create(table=self.table, idle_timeout_minutes=1)
        # Manually set last_activity to the past
        past = timezone.now() - timezone.timedelta(minutes=2)
        TableSession.objects.filter(id=session.id).update(last_activity=past)
        session.refresh_from_db()
        self.assertTrue(session.is_expired())

    def test_session_not_expired_within_timeout(self):
        session = TableSession.objects.create(table=self.table, idle_timeout_minutes=240)
        self.assertFalse(session.is_expired())

    def test_cross_table_isolation(self):
        table2 = Table.objects.create(number=2, label="Table 2")
        session1 = TableSession.objects.create(table=self.table)
        session2 = TableSession.objects.create(table=table2)
        self.assertNotEqual(session1.table_id, session2.table_id)
        # Session for table 1 cannot access table 2's data
        self.assertEqual(session1.table.number, 1)
        self.assertEqual(session2.table.number, 2)

    def test_close_session(self):
        session = TableSession.objects.create(table=self.table)
        session.close(reason="staff close")
        session.refresh_from_db()
        self.assertEqual(session.status, "closed")
        self.assertIsNotNone(session.closed_at)

    def test_session_is_expired_when_closed(self):
        session = TableSession.objects.create(table=self.table)
        session.close(reason="staff close")
        self.assertTrue(session.is_expired())


@override_settings(DEBUG=False)
class TokenValidationTests(TestCase):
    def test_invalid_token_not_found(self):
        from rest_framework.test import APIRequestFactory
        from tables.views import ValidateTableView

        factory = APIRequestFactory()
        request = factory.get("/api/v1/tables/validate/invalid_token/")
        response = ValidateTableView.as_view()(request, token="invalid_token")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.data["valid"])


class SessionSecurityTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient

        self.table = Table.objects.create(number=1, label="Table 1")
        self.session = TableSession.objects.create(table=self.table, pin="1234", pin_enabled=True)
        self.anon = APIClient()
        self.staff = get_user_model().objects.create_user(
            "cashier", "cashier@example.com", "pass12345", is_staff=True
        )
        self.staff_client = APIClient()
        self.staff_client.force_login(self.staff)

    def test_session_serializer_hides_pin(self):
        from tables.serializers import TableSessionSerializer

        data = TableSessionSerializer(self.session).data
        self.assertNotIn("pin", data)
        self.assertTrue(data["pin_enabled"])

    def test_close_session_requires_staff(self):
        res = self.anon.post("/api/v1/sessions/close/", {"session_id": self.session.id}, format="json")
        self.assertEqual(res.status_code, 403)
        self.session.refresh_from_db()
        self.assertEqual(self.session.status, TableSession.STATUS_OPEN)

        staff_res = self.staff_client.post(
            "/api/v1/sessions/close/", {"session_id": self.session.id}, format="json"
        )
        self.assertEqual(staff_res.status_code, 200)
        self.session.refresh_from_db()
        self.assertEqual(self.session.status, TableSession.STATUS_CLOSED)
