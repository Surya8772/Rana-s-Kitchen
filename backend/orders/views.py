from django.db import IntegrityError, transaction, models
from django.http import StreamingHttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render, get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_exempt
from django.utils.decorators import method_decorator
import json
import time
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from menu.models import MenuItem
from tables.sessions import SESSION_COOKIE_NAME, get_open_session, get_session

from .models import Order, OrderItem
from .serializers import OrderSerializer

MAX_LINES = 50
MAX_QUANTITY_PER_ITEM = 20


def staff_required(view_func):
    """Allow only authenticated staff (kitchen/admin). Customers get 403."""

    def wrapped(request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_staff):
            return HttpResponseForbidden("Staff only")
        return view_func(request, *args, **kwargs)

    return wrapped


@method_decorator(csrf_exempt, name="dispatch")
class OrderStatusTransitionView(APIView):
    """Staff-only: change an order's status (placed → preparing → ready → served/cancelled)."""

    def post(self, request, pk):
        if not (request.user.is_authenticated and request.user.is_staff):
            return Response({"error": "Staff only"}, status=status.HTTP_403_FORBIDDEN)
        order = get_object_or_404(Order, pk=pk)
        new_status = request.data.get("status")
        valid = dict(Order.STATUS_CHOICES)
        if new_status not in valid:
            return Response(
                {"error": f"Invalid status. Allowed: {', '.join(valid)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        order.status = new_status
        order.save(update_fields=["status", "updated_at"])
        return Response(
            {
                "id": order.id,
                "status": order.status,
                "updated_at": order.updated_at.isoformat(),
            }
        )


@ensure_csrf_cookie
def kitchen_dashboard(request):
    """Server-rendered kitchen board. Staff only."""
    if not (request.user.is_authenticated and request.user.is_staff):
        return redirect("/admin/login/?next=/kitchen/")
    orders = (
        Order.objects.select_related("table_session__table")
        .prefetch_related("items")
        .order_by("-created_at")
    )
    return render(request, "orders/kitchen.html", {"orders": orders})


def order_stream(request):
    """Server-sent events: pushes full order list whenever any order changes.

    Staff see all orders. Customers see only their own table session's orders.

    Shortcut: long-polls updated_at every 3s, tying up one worker per connection.
    Fine for dev/single-kiosk; production should use Redis pub/sub or Channels.
    """
    session = get_session(request)
    is_staff = request.user.is_authenticated and request.user.is_staff
    if not is_staff and session is None:
        return HttpResponseForbidden("Staff or table session required")

    def event_stream():
        last_max = None
        sent_initial = False
        while True:
            agg = Order.objects.aggregate(m=models.Max("updated_at"))
            current_max = agg["m"]
            if not sent_initial:
                sent_initial = True
                last_max = current_max
                orders = _orders_payload(is_staff, session)
                yield f"data: {json.dumps({'type': 'init', 'orders': orders})}\n\n"
            elif current_max is not None and current_max != last_max:
                last_max = current_max
                orders = _orders_payload(is_staff, session)
                yield f"data: {json.dumps({'type': 'update', 'orders': orders})}\n\n"
            time.sleep(3)

    response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


def _orders_payload(is_staff=False, session=None):
    queryset = Order.objects.select_related("table_session__table").prefetch_related("items")
    if not is_staff and session is not None:
        queryset = queryset.filter(table_session=session)
    return [
        {
            "id": o.id,
            "status": o.status,
            "table_number": o.table_session.table.number,
            "total_paise": o.total_paise,
            "created_at": o.created_at.isoformat(),
            "updated_at": o.updated_at.isoformat(),
            "items": [
                {
                    "name": i.name,
                    "quantity": i.quantity,
                    "price_paise": i.price_paise,
                }
                for i in o.items.all()
            ],
        }
        for o in queryset.order_by("-created_at")
    ]


class OrderCreateThrottle(AnonRateThrottle):
    """Rate limit order placement per table session (not per IP).

    Multiple customers on the same Wi-Fi share one IP; keying by the
    table session cookie keeps the limit fair and per-table.
    """
    rate = "30/minute"

    def get_cache_key(self, request, view):
        session_id = request.COOKIES.get(SESSION_COOKIE_NAME)
        ident = session_id if session_id else self.get_ident(request)
        return self.cache_format % {
            "scope": self.scope,
            "ident": ident,
        }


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
