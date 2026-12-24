from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from staff.models import StaffProfile
from staff.permissions import has_staff_role

from .images import process_food_image
from .models import Category, MenuAuditLog, MenuItem
from .serializers import MenuItemSerializer


def _owner_only():
    return Response({"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN)


def _serialize_item(item: MenuItem) -> dict:
    data = MenuItemSerializer(item).data
    data["category_id"] = item.category_id
    data["category_name"] = item.category.name
    data["is_archived"] = item.is_archived
    return data


class AdminMenuOverviewView(APIView):
    """Owner-only: list all categories, items (including archived), and recent audit logs."""

    def get(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()

        categories = Category.objects.prefetch_related("items").order_by("sort_order", "name")
        cat_data = [
            {
                "id": c.id,
                "name": c.name,
                "slug": c.slug,
                "sort_order": c.sort_order,
                "is_archived": c.is_archived,
                "items": [_serialize_item(i) for i in c.items.all().order_by("sort_order", "name")],
            }
            for c in categories
        ]
        logs = MenuAuditLog.objects.select_related("item", "actor")[:50]
        log_data = [
            {
                "id": log.id,
                "item_name": log.item.name,
                "actor": log.actor.username if log.actor else "System",
                "field_name": log.field_name,
                "old_value": log.old_value,
                "new_value": log.new_value,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]
        return Response({"categories": cat_data, "audit_logs": log_data})


class AdminCategoryListCreateView(APIView):
    """Owner-only: create a menu category."""

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        name = str(request.data.get("name") or "").strip()
        if not name:
            return Response({"error": "Category name is required."}, status=status.HTTP_400_BAD_REQUEST)
        slug = str(request.data.get("slug") or slugify(name)).strip()
        if Category.objects.filter(slug=slug).exists():
            return Response({"error": "Category slug already exists."}, status=status.HTTP_400_BAD_REQUEST)
        sort_order = int(request.data.get("sort_order") or 0)
        cat = Category.objects.create(name=name, slug=slug, sort_order=sort_order)
        return Response(
            {"id": cat.id, "name": cat.name, "slug": cat.slug, "sort_order": cat.sort_order, "is_archived": cat.is_archived},
            status=status.HTTP_201_CREATED,
        )


class AdminCategoryDetailView(APIView):
    """Owner-only: edit or archive a category."""

    def patch(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        cat = get_object_or_404(Category, pk=pk)
        if "name" in request.data:
            cat.name = str(request.data["name"]).strip() or cat.name
        if "sort_order" in request.data:
            cat.sort_order = int(request.data["sort_order"])
        if "is_archived" in request.data:
            cat.is_archived = bool(request.data["is_archived"])
        cat.save()
        return Response(
            {"id": cat.id, "name": cat.name, "slug": cat.slug, "sort_order": cat.sort_order, "is_archived": cat.is_archived}
        )


class AdminMenuItemListCreateView(APIView):
    """Owner-only: create a menu item."""

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        name = str(request.data.get("name") or "").strip()
        category_id = request.data.get("category_id")
        price_paise = request.data.get("price_paise")
        if not name or not category_id:
            return Response({"error": "Name and category_id are required."}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(price_paise, int) or price_paise <= 0:
            return Response({"error": "price_paise must be a positive integer."}, status=status.HTTP_400_BAD_REQUEST)
        category = get_object_or_404(Category, pk=category_id)
        slug = str(request.data.get("slug") or slugify(name)).strip()
        item = MenuItem.objects.create(
            category=category,
            name=name,
            slug=slug,
            description=str(request.data.get("description") or "").strip(),
            price_paise=price_paise,
            spice_level=min(3, max(0, int(request.data.get("spice_level") or 0))),
            is_jain_friendly=bool(request.data.get("is_jain_friendly", False)),
            is_available=bool(request.data.get("is_available", True)),
            sort_order=int(request.data.get("sort_order") or 0),
        )
        MenuAuditLog.objects.create(
            item=item,
            actor=request.user,
            field_name="price_paise",
            old_value="0",
            new_value=str(item.price_paise),
        )
        return Response(_serialize_item(item), status=status.HTTP_201_CREATED)


class AdminMenuItemDetailView(APIView):
    """Owner-only: edit or archive a menu item, logging price and availability changes."""

    def patch(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        item = get_object_or_404(MenuItem, pk=pk)
        old_price = item.price_paise
        old_avail = item.is_available

        if "category_id" in request.data:
            item.category = get_object_or_404(Category, pk=request.data["category_id"])
        if "name" in request.data:
            item.name = str(request.data["name"]).strip() or item.name
        if "description" in request.data:
            item.description = str(request.data["description"]).strip()
        if "price_paise" in request.data:
            p = request.data["price_paise"]
            if not isinstance(p, int) or p <= 0:
                return Response({"error": "price_paise must be a positive integer."}, status=status.HTTP_400_BAD_REQUEST)
            item.price_paise = p
        if "spice_level" in request.data:
            item.spice_level = min(3, max(0, int(request.data["spice_level"])))
        if "is_jain_friendly" in request.data:
            item.is_jain_friendly = bool(request.data["is_jain_friendly"])
        if "is_available" in request.data:
            item.is_available = bool(request.data["is_available"])
        if "is_archived" in request.data:
            item.is_archived = bool(request.data["is_archived"])
        if "sort_order" in request.data:
            item.sort_order = int(request.data["sort_order"])

        with transaction.atomic():
            item.save()
            if item.price_paise != old_price:
                MenuAuditLog.objects.create(
                    item=item,
                    actor=request.user,
                    field_name="price_paise",
                    old_value=str(old_price),
                    new_value=str(item.price_paise),
                )
            if item.is_available != old_avail:
                MenuAuditLog.objects.create(
                    item=item,
                    actor=request.user,
                    field_name="is_available",
                    old_value=str(old_avail),
                    new_value=str(item.is_available),
                )

        return Response(_serialize_item(item))


class AdminBulkPriceAdjustView(APIView):
    """Owner-only: preview or apply percentage price adjustment."""

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        try:
            pct = Decimal(str(request.data.get("percent")))
        except InvalidOperation:
            return Response({"error": "Valid percent is required."}, status=status.HTTP_400_BAD_REQUEST)
        if pct < Decimal(-90) or pct > Decimal(200):
            return Response({"error": "Percent must be between -90 and 200."}, status=status.HTTP_400_BAD_REQUEST)

        preview = bool(request.data.get("preview", True))
        cat_id = request.data.get("category_id")
        qs = MenuItem.objects.filter(is_archived=False).order_by("sort_order", "name")
        if cat_id:
            qs = qs.filter(category_id=cat_id)

        factor = Decimal(1) + (pct / Decimal(100))
        changes = []
        for item in qs:
            new_price = int((Decimal(item.price_paise) * factor).quantize(Decimal(1), rounding=ROUND_HALF_UP))
            new_price = max(100, new_price)
            changes.append(
                {
                    "id": item.id,
                    "name": item.name,
                    "old_price_paise": item.price_paise,
                    "new_price_paise": new_price,
                }
            )

        if not preview:
            with transaction.atomic():
                for c in changes:
                    if c["new_price_paise"] != c["old_price_paise"]:
                        MenuItem.objects.filter(pk=c["id"]).update(price_paise=c["new_price_paise"])
                        MenuAuditLog.objects.create(
                            item_id=c["id"],
                            actor=request.user,
                            field_name="price_paise",
                            old_value=str(c["old_price_paise"]),
                            new_value=str(c["new_price_paise"]),
                        )

        return Response({"preview": preview, "changes": changes})


class AdminReorderItemsView(APIView):
    """Owner-only: update sort_order for dragged menu items."""

    def post(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        item_ids = request.data.get("item_ids")
        if not isinstance(item_ids, list):
            return Response({"error": "item_ids list is required."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            for idx, item_id in enumerate(item_ids):
                if isinstance(item_id, int):
                    MenuItem.objects.filter(pk=item_id).update(sort_order=idx)
        return Response({"status": "reordered"})


class AdminMenuItemImageView(APIView):
    """Owner-only: upload, validate, resize, and convert menu item photo to WebP."""

    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        item = get_object_or_404(MenuItem, pk=pk)
        uploaded = request.FILES.get("image")
        if uploaded is None:
            return Response({"error": "Image file is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            webp_file = process_food_image(uploaded, item.slug)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        item.image.save(webp_file.name, webp_file, save=False)
        item.image_is_placeholder = False
        item.save(update_fields=["image", "image_is_placeholder", "updated_at"])
        return Response(_serialize_item(item))


class AdminMenuItemRevertImageView(APIView):
    """Owner-only: one-click revert to placeholder image."""

    def post(self, request, pk):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return _owner_only()
        item = get_object_or_404(MenuItem, pk=pk)
        if item.image:
            item.image.delete(save=False)
        item.image = None
        item.image_is_placeholder = True
        item.save(update_fields=["image", "image_is_placeholder", "updated_at"])
        return Response(_serialize_item(item))
