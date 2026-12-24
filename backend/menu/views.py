from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from staff.models import StaffProfile
from staff.permissions import has_staff_role

from .models import Category, MenuAuditLog, MenuItem
from .serializers import CategorySerializer


class MenuView(APIView):
    """Categories with their available, non-archived items, 2-3 queries total."""

    def get(self, request):
        categories = (
            Category.objects.filter(
                is_archived=False,
                items__is_available=True,
                items__is_archived=False,
            )
            .distinct()
            .prefetch_related(
                Prefetch(
                    "items",
                    queryset=MenuItem.objects.filter(
                        is_available=True, is_archived=False
                    ).order_by("sort_order", "name"),
                )
            )
            .order_by("sort_order", "name")
        )
        serializer = CategorySerializer(categories, many=True, context={"request": request})
        return Response(serializer.data)


class MenuItemAvailabilityView(APIView):
    """Staff-only: toggle or set a menu item's sold-out/available state."""

    def post(self, request, pk):
        if not has_staff_role(
            request.user,
            StaffProfile.ROLE_OWNER,
            StaffProfile.ROLE_CASHIER,
            StaffProfile.ROLE_KITCHEN,
        ):
            return Response({"error": "Staff only"}, status=status.HTTP_403_FORBIDDEN)
        item = get_object_or_404(MenuItem, pk=pk)
        old_val = item.is_available
        if "is_available" in request.data:
            raw = request.data.get("is_available")
            if not isinstance(raw, bool):
                return Response(
                    {"error": "is_available must be a boolean."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            item.is_available = raw
        else:
            item.is_available = not item.is_available
        if item.is_available != old_val:
            item.save(update_fields=["is_available", "updated_at"])
            MenuAuditLog.objects.create(
                item=item,
                actor=request.user,
                field_name="is_available",
                old_value=str(old_val),
                new_value=str(item.is_available),
            )
        return Response({"id": item.id, "is_available": item.is_available})
