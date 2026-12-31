from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from tables.models import Table, TableSession
from tables.sessions import SESSION_COOKIE_NAME

from ..models import Review


class ReviewApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.table = Table.objects.create(number=1)
        self.session = TableSession.objects.create(table=self.table)
        self.client = APIClient()
        self.client.cookies[SESSION_COOKIE_NAME] = str(self.session.id)

    def test_list_empty_reviews(self):
        res = APIClient().get("/api/v1/reviews/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["reviews"], [])
        self.assertEqual(res.data["summary"], {"average": 0.0, "count": 0})

    def test_submit_requires_open_session(self):
        res = APIClient().post(
            "/api/v1/reviews/", {"rating": 5, "comment": "Great"}, format="json"
        )
        self.assertEqual(res.status_code, 403)

    def test_submit_valid_review(self):
        res = self.client.post(
            "/api/v1/reviews/",
            {"rating": 4, "comment": "Loved the paneer", "customer_name": "Aman"},
            format="json",
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["rating"], 4)
        self.assertEqual(res.data["customer_name"], "Aman")
        self.assertEqual(Review.objects.count(), 1)

    def test_rating_out_of_range_rejected(self):
        for bad in (0, 6, -1):
            res = self.client.post(
                "/api/v1/reviews/", {"rating": bad, "comment": "x"}, format="json"
            )
            self.assertEqual(res.status_code, 400, bad)

    def test_list_includes_average_and_count(self):
        Review.objects.create(table_session=self.session, rating=5, comment="Nice")
        Review.objects.create(table_session=self.session, rating=3, comment="Okay")
        res = APIClient().get("/api/v1/reviews/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["summary"]["count"], 2)
        self.assertEqual(res.data["summary"]["average"], 4.0)
