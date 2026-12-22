from rest_framework.response import Response
from rest_framework.views import APIView

from .models import RestaurantSettings
from .serializers import RestaurantSettingsSerializer


class HealthView(APIView):
    """Liveness/readiness probe. Returns 200 when the backend is up."""

    authentication_classes: list = []
    permission_classes: list = []

    def get(self, request):
        return Response({"status": "ok"})


class ApiIndexView(APIView):
    """Root page so http://localhost:8000/ shows the backend is alive."""

    authentication_classes: list = []
    permission_classes: list = []

    def get(self, request):
        return Response(
            {
                "name": "RANA's Kitchen API",
                "health": "/health/",
                "menu": "/api/v1/menu/",
                "restaurant": "/api/v1/restaurant/",
                "tables": "/api/v1/tables/validate/<token>/",
            }
        )


class RestaurantSettingsView(APIView):
    """Public read-only restaurant settings. Empty slots render empty until filled."""

    def get(self, request):
        settings = RestaurantSettings.load()
        if settings is None:
            return Response({})
        serializer = RestaurantSettingsSerializer(settings)
        return Response(serializer.data)
