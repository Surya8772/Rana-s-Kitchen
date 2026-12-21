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
