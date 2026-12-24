from django.db.utils import IntegrityError
from django.test import TestCase
from rest_framework.test import APIRequestFactory

from menu.models import Category, MenuItem
from menu.views import MenuView


class MenuItemConstraintTests(TestCase):
    def test_price_must_be_positive(self):
        category = Category.objects.create(name="Drinks", slug="drinks")
        with self.assertRaises(IntegrityError):
            MenuItem.objects.create(
                category=category,
                slug="water",
                name="Packaged Water",
                price_paise=0,
            )


class MenuSeedIdempotencyTests(TestCase):
    def test_seed_is_idempotent(self):
        from django.core.management import call_command

        call_command("seed_menu")
        first_count = MenuItem.objects.count()
        call_command("seed_menu")
        second_count = MenuItem.objects.count()
        self.assertEqual(first_count, second_count)
        self.assertEqual(first_count, 62)


class MenuApiQueryCountTests(TestCase):
    def setUp(self):
        from django.core.management import call_command

        call_command("seed_menu")
        self.factory = APIRequestFactory()

    def test_menu_endpoint_shape(self):
        request = self.factory.get("/api/v1/menu/")
        response = MenuView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        data = response.data
        self.assertGreaterEqual(len(data), 1)
        category = data[0]
        self.assertIn("slug", category)
        self.assertIn("name", category)
        self.assertIn("items", category)
        self.assertGreaterEqual(len(category["items"]), 1)
        item = category["items"][0]
        self.assertIn("slug", item)
        self.assertIn("name", item)
        self.assertIn("price_paise", item)
        self.assertIn("is_available", item)
        self.assertIn("image_is_placeholder", item)

    def test_menu_endpoint_query_count(self):
        request = self.factory.get("/api/v1/menu/")
        with self.assertNumQueries(2):
            MenuView.as_view()(request)

    def test_staff_can_toggle_availability(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient

        item = MenuItem.objects.first()
        anon = APIClient()
        self.assertEqual(anon.post(f"/api/v1/menu/items/{item.id}/availability/").status_code, 403)

        staff = get_user_model().objects.create_user(
            "kitchen", "kitchen@example.com", "pass12345", is_staff=True
        )
        client = APIClient()
        client.force_login(staff)
        res = client.post(f"/api/v1/menu/items/{item.id}/availability/")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.data["is_available"])

        res2 = client.post(
            f"/api/v1/menu/items/{item.id}/availability/",
            {"is_available": True},
            format="json",
        )
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.data["is_available"])


class AdminMenuManagerTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        from rest_framework.test import APIClient
        from staff.models import StaffProfile

        User = get_user_model()
        self.owner = User.objects.create_user("owner", "o@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.owner, role=StaffProfile.ROLE_OWNER, must_change_password=False)
        self.cashier = User.objects.create_user("cashier", "c@example.com", "StrongPass!123", is_staff=True)
        StaffProfile.objects.create(user=self.cashier, role=StaffProfile.ROLE_CASHIER, must_change_password=False)

        self.owner_client = APIClient()
        self.owner_client.force_login(self.owner)
        self.cashier_client = APIClient()
        self.cashier_client.force_login(self.cashier)

        self.cat = Category.objects.create(name="Starters", slug="starters")
        self.item = MenuItem.objects.create(
            category=self.cat, name="Paneer Tikka", slug="paneer-tikka", price_paise=24000
        )

    def test_owner_only_and_archive_excludes_from_public_menu(self):
        self.assertEqual(self.cashier_client.get("/api/v1/admin/menu/").status_code, 403)
        self.assertEqual(self.owner_client.get("/api/v1/admin/menu/").status_code, 200)

        arch = self.owner_client.patch(
            f"/api/v1/admin/menu/items/{self.item.id}/",
            {"is_archived": True},
            format="json",
        )
        self.assertEqual(arch.status_code, 200)
        public = self.owner_client.get("/api/v1/menu/")
        self.assertEqual(len(public.data), 0)

    def test_price_audit_log_and_bulk_adjust(self):
        from menu.models import MenuAuditLog

        preview = self.owner_client.post(
            "/api/v1/admin/menu/items/bulk-price/",
            {"percent": 10, "preview": True},
            format="json",
        )
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.data["changes"][0]["new_price_paise"], 26400)
        self.item.refresh_from_db()
        self.assertEqual(self.item.price_paise, 24000)

        apply_res = self.owner_client.post(
            "/api/v1/admin/menu/items/bulk-price/",
            {"percent": 10, "preview": False},
            format="json",
        )
        self.assertEqual(apply_res.status_code, 200)
        self.item.refresh_from_db()
        self.assertEqual(self.item.price_paise, 26400)
        self.assertEqual(MenuAuditLog.objects.filter(item=self.item, field_name="price_paise").count(), 1)

    def test_image_upload_webp_conversion_and_revert(self):
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        buf = BytesIO()
        Image.new("RGB", (1200, 1200), color="orange").save(buf, format="PNG")
        upload = SimpleUploadedFile("dish.png", buf.getvalue(), content_type="image/png")

        res = self.owner_client.post(
            f"/api/v1/admin/menu/items/{self.item.id}/image/",
            {"image": upload},
            format="multipart",
        )
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.data["image_is_placeholder"])
        self.assertTrue(res.data["image_url"].endswith(".webp"))

        rev = self.owner_client.post(f"/api/v1/admin/menu/items/{self.item.id}/revert-image/")
        self.assertEqual(rev.status_code, 200)
        self.assertTrue(rev.data["image_is_placeholder"])
        self.assertIsNone(rev.data["image_url"])
