from django.db.models import Avg, Count
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from tables.sessions import SESSION_COOKIE_NAME, get_open_session

from .models import Review
from .serializers import ReviewSerializer


class ReviewSubmitThrottle(AnonRateThrottle):
    """Rate limit review submissions per table session (not per IP)."""

    rate = "5/minute"
    scope = "review_submit"

    def get_cache_key(self, request, view):
        session_id = request.COOKIES.get(SESSION_COOKIE_NAME)
        ident = session_id if session_id else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class ReviewListCreateView(APIView):
    """Public: list customer reviews and submit a new one.

    Listing is open; submitting requires an open table session so reviews
    come from actual diners.
    """

    def get_throttles(self):
        if self.request.method == "POST":
            return [ReviewSubmitThrottle()]
        return []

    def get(self, request):
        reviews = Review.objects.all()[:100]
        summary = Review.objects.aggregate(average=Avg("rating"), count=Count("id"))
        return Response(
            {
                "summary": {
                    "average": round(summary["average"] or 0, 2),
                    "count": summary["count"],
                },
                "reviews": ReviewSerializer(reviews, many=True).data,
            }
        )

    def post(self, request):
        session = get_open_session(request)
        if session is None:
            return Response(
                {"error": "No open table session. Scan the table QR code again."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ReviewSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        review = serializer.save(table_session=session)
        session.touch()
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)
