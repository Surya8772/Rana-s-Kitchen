from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from menu.models import MenuItem
from tables.sessions import get_open_session

from .models import Order, OrderItem
from .serializers import OrderSerializer

MAX_LINES = 50
MAX_QUANTITY_PER_ITEM = 20


class OrderCreateThrottle(AnonRateThrottle):
    """Rate limit order placement; reading your own orders is not limited."""

    rate = "10/minute"


def _error(message, http_status=status.HTTP_400_BAD_REQUEST, **extra):
    return Response({"error": message, **extra}, status=http_status)


def _no_session():
    return _error(
        "No open table session. Scan the table QR code again.",
        status.HTTP_403_FORBIDDEN,
    )


def _parse_quantities(raw_items):
    """Return ({menu_item_id: quantity}, error_message)."""
    if not isinstance(raw_items, list) or not raw_items:
        return None, "Order must contain at least one item."
    if len(raw_items) > MAX_LINES:
        return None, f"An order can contain at most {MAX_LINES} lines."

    quantities = {}
    for line in raw_items:
        if not isinstance(line, dict):
            return None, "Each order line must be an object."
        item_id = line.get("menu_item_id")
        quantity = line.get("quantity")
        if isinstance(item_id, bool) or not isinstance(item_id, int):
            return None, "Each order line needs an integer menu_item_id."
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            return None, "Each order line needs a quantity of 1 or more."
        quantities[item_id] = quantities.get(item_id, 0) + quantity

    if any(q > MAX_QUANTITY_PER_ITEM for q in quantities.values()):
        return None, f"Quantity per item cannot exceed {MAX_QUANTITY_PER_ITEM}."
    return quantities, None


class OrderListCreateView(APIView):
    """List this table session's orders, or place a new one."""

    def get_throttles(self):
        if self.request.method == "POST":
            return [OrderCreateThrottle()]
        return []

    def get(self, request):
        session = get_open_session(request)
        if session is None:
            return _no_session()
        orders = session.orders.select_related("table_session__table").prefetch_related(
            "items"
        )
        return Response(OrderSerializer(orders, many=True).data)

    def post(self, request):
        session = get_open_session(request)
        if session is None:
            return _no_session()

        key = (request.headers.get("Idempotency-Key") or "").strip()
        if not key or len(key) > 64:
            return _error("Idempotency-Key header is required (max 64 characters).")

        existing = Order.objects.filter(
            table_session=session, idempotency_key=key
        ).first()
        if existing is not None:
            return Response(OrderSerializer(existing).data, status=status.HTTP_200_OK)

        quantities, problem = _parse_quantities(request.data.get("items"))
        if problem is not None:
            return _error(problem)

        menu_items = {
            item.id: item for item in MenuItem.objects.filter(id__in=quantities)
        }
        missing = sorted(set(quantities) - set(menu_items))
        if missing:
            return _error("Some items are no longer on the menu.", item_ids=missing)
        unavailable = [item.name for item in menu_items.values() if not item.is_available]
        if unavailable:
            return _error(f"Unavailable right now: {', '.join(unavailable)}.")

        # Prices come from the database, never from the request.
        total = sum(
            menu_items[item_id].price_paise * quantity
            for item_id, quantity in quantities.items()
        )

        try:
            with transaction.atomic():
                order = Order.objects.create(
                    table_session=session, idempotency_key=key, total_paise=total
                )
                OrderItem.objects.bulk_create(
                    [
                        OrderItem(
                            order=order,
                            menu_item=menu_items[item_id],
                            name=menu_items[item_id].name,
                            price_paise=menu_items[item_id].price_paise,
                            quantity=quantity,
                        )
                        for item_id, quantity in quantities.items()
                    ]
                )
        except IntegrityError:
            # Concurrent retry with the same key: return what was stored.
            existing = Order.objects.filter(
                table_session=session, idempotency_key=key
            ).first()
            if existing is None:
                raise
            return Response(OrderSerializer(existing).data, status=status.HTTP_200_OK)

        session.touch()
        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)


class OrderDetailView(APIView):
    """One order, only if it belongs to this request's table session."""

    def get(self, request, pk):
        session = get_open_session(request)
        if session is None:
            return _no_session()
        order = (
            Order.objects.filter(pk=pk, table_session=session)
            .select_related("table_session__table")
            .prefetch_related("items")
            .first()
        )
        if order is None:
            return _error("Order not found.", status.HTTP_404_NOT_FOUND)
        return Response(OrderSerializer(order).data)
