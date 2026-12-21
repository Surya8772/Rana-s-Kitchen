from django.test import TestCase
from rest_framework.test import APIRequestFactory

from restaurant.models import RestaurantSettings
from restaurant.views import RestaurantSettingsView


class RestaurantSettingsTests(TestCase):
    def test_empty_settings_return_empty_object(self):
        factory = APIRequestFactory()
        request = factory.get("/api/v1/restaurant/")
        response = RestaurantSettingsView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {})

    def test_settings_shape(self):
        RestaurantSettings.objects.create(
            name="RANA's Kitchen",
            address="Okni, Hazaribagh, Jharkhand",
        )
        factory = APIRequestFactory()
        request = factory.get("/api/v1/restaurant/")
        response = RestaurantSettingsView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        data = response.data
        self.assertEqual(data["name"], "RANA's Kitchen")
        self.assertEqual(data["address"], "Okni, Hazaribagh, Jharkhand")
        self.assertIsNone(data["phone"])
        self.assertIsNone(data["email"])
