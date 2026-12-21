from rest_framework.response import Response
from rest_framework.views import APIView

from .models import RestaurantSettings
from .serializers import RestaurantSettingsSerializer


class RestaurantSettingsView(APIView):
    """Public read-only restaurant settings. Empty slots render empty until filled."""

    def get(self, request):
        settings = RestaurantSettings.load()
        if settings is None:
            return Response({})
        serializer = RestaurantSettingsSerializer(settings)
        return Response(serializer.data)
