from django.db.models import Prefetch
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, MenuItem
from .serializers import CategorySerializer


class MenuView(APIView):
    """Categories with their available items, 2-3 queries total."""

    def get(self, request):
        categories = (
            Category.objects.filter(items__is_available=True)
            .distinct()
            .prefetch_related(
                Prefetch(
                    "items",
                    queryset=MenuItem.objects.filter(is_available=True).order_by(
                        "sort_order", "name"
                    ),
                )
            )
            .order_by("sort_order", "name")
        )
        serializer = CategorySerializer(categories, many=True, context={"request": request})
        return Response(serializer.data)
