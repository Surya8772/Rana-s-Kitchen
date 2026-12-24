from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from staff.models import StaffProfile
from staff.permissions import has_staff_role

from .models import Banner, Offer
from .serializers import BannerSerializer, OfferSerializer


def _owner_only():
    return Response({"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN)


class PublicLiveBannersView(APIView):
    """Public: return currently live banners ordered by priority."""

    authentication_classes: list = []
    permission_classes: list = []

    def get(self, request):
        now = timezone.now()
        banners = (
            Banner.objects.filter(
                is_active=True, starts_at__lte=now, ends_at__gte=now
            )
            .select_related("cta_item", "cta_category", "offer")
            .order_by("-priority", "-created_at")
        )
        return Response(BannerSerializer(banners, many=True).data)


class AdminBannerListCreateView(APIView):
    """Owner-only: list all banners (draft/scheduled/live/expired) or create one."""

    def get(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        banners = Banner.objects.select_related("cta_item", "cta_category", "offer").all()
        return Response(BannerSerializer(banners, many=True).data)

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        serializer = BannerSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        banner = serializer.save()
        return Response(BannerSerializer(banner).data, status=status.HTTP_201_CREATED)


class AdminBannerDetailView(APIView):
    """Owner-only: update or delete a banner."""

    def patch(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        banner = get_object_or_404(Banner, pk=pk)
        serializer = BannerSerializer(banner, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        banner = serializer.save()
        return Response(BannerSerializer(banner).data)

    def delete(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        banner = get_object_or_404(Banner, pk=pk)
        banner.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminOfferListCreateView(APIView):
    """Owner-only: list or create server-side discount offers."""

    def get(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        offers = Offer.objects.prefetch_related("applicable_items", "applicable_categories").all()
        return Response(OfferSerializer(offers, many=True).data)

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        serializer = OfferSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        offer = serializer.save()
        if isinstance(request.data.get("applicable_item_ids"), list):
            offer.applicable_items.set(request.data["applicable_item_ids"])
        if isinstance(request.data.get("applicable_category_ids"), list):
            offer.applicable_categories.set(request.data["applicable_category_ids"])
        return Response(OfferSerializer(offer).data, status=status.HTTP_201_CREATED)


class AdminOfferDetailView(APIView):
    """Owner-only: update or delete an offer."""

    def patch(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        offer = get_object_or_404(Offer, pk=pk)
        serializer = OfferSerializer(offer, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        offer = serializer.save()
        if isinstance(request.data.get("applicable_item_ids"), list):
            offer.applicable_items.set(request.data["applicable_item_ids"])
        if isinstance(request.data.get("applicable_category_ids"), list):
            offer.applicable_categories.set(request.data["applicable_category_ids"])
        return Response(OfferSerializer(offer).data)

    def delete(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        offer = get_object_or_404(Offer, pk=pk)
        offer.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
