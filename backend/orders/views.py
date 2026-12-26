from django.db import IntegrityError, transaction, models
from django.http import StreamingHttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET
import json
import time
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from billing.models import Bill, BillRequest
from menu.models import MenuItem
from tables.sessions import SESSION_COOKIE_NAME, get_open_session

from .models import Order, OrderEvent, OrderItem, WaiterCall
from .serializers import OrderSerializer, WaiterCallSerializer

MAX_LINES = 50
MAX_QUANTITY_PER_ITEM = 20


def staff_required(view_func):
    """Allow only authenticated staff (kitchen/admin). Customers get 403."""

    def wrapped(request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_staff):
            return HttpResponseForbidden("Staff only")
        return view_func(request, *args, **kwargs)

    return wrapped


VALID_TRANSITIONS = {
    Order.STATUS_PLACED: {Order.STATUS_PREPARING, Order.STATUS_CANCELLED},
    Order.STATUS_PREPARING: {Order.STATUS_READY, Order.STATUS_CANCELLED},
    Order.STATUS_READY: {Order.STATUS_SERVED, Order.STATUS_CANCELLED},
    Order.STATUS_SERVED: set(),
    Order.STATUS_CANCELLED: set(),
}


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
        allowed_next = VALID_TRANSITIONS.get(order.status, set())
        if new_status not in allowed_next:
            return Response(
                {"error": f"Cannot transition from {order.status} to {new_status}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reason = str(request.data.get("reason") or "").strip()[:255]
        if new_status == Order.STATUS_CANCELLED and not reason:
            return Response(
                {"error": "A cancellation reason is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        old_status = order.status
        order.status = new_status
        update_fields = ["status", "updated_at"]
        if new_status == Order.STATUS_CANCELLED:
            order.cancel_reason = reason
            update_fields.append("cancel_reason")
        order.save(update_fields=update_fields)
        OrderEvent.objects.create(
            order=order,
            actor=request.user,
            from_status=old_status,
            to_status=new_status,
            note=reason,
        )
        return Response(
            {
                "id": order.id,
                "status": order.status,
                "cancel_reason": order.cancel_reason,
                "updated_at": order.updated_at.isoformat(),
            }
        )


@require_GET
@ensure_csrf_cookie
def kitchen_dashboard(request):
    """Server-rendered kitchen board. Staff only."""
    if not (request.user.is_authenticated and request.user.is_staff):
        return redirect("/admin/login/?next=/kitchen/")
    orders = (
        Order.objects.select_related("table_session__table")
        .prefetch_related("items", "events__actor")
        .order_by("-created_at")
    )
    alerts = WaiterCall.objects.filter(status=WaiterCall.STATUS_OPEN).select_related(
        "table_session__table"
    )
    bill_requests = BillRequest.objects.filter(
        status=BillRequest.STATUS_OPEN
    ).select_related("table_session__table")
    unpaid_bills = Bill.objects.filter(status=Bill.STATUS_ISSUED).select_related(
        "table_session__table"
    )
    menu_items = MenuItem.objects.select_related("category").order_by(
        "category__sort_order", "sort_order", "name"
    )
    return render(
        request,
        "orders/kitchen.html",
        {
            "orders": orders,
            "alerts": alerts,
            "bill_requests": bill_requests,
            "unpaid_bills": unpaid_bills,
            "menu_items": menu_items,
        },
    )


@require_GET
def order_stream(request):
    """Server-sent events: pushes full order list whenever any order changes.

    Staff see all orders. Customers see only their own table session's orders.

    Shortcut: long-polls updated_at every 3s, tying up one worker per connection.
    Fine for dev/single-kiosk; production should use Redis pub/sub or Channels.
    """
    is_staff = request.user.is_authenticated and request.user.is_staff
    session = None if is_staff else get_open_session(request)
    if not is_staff and session is None:
        return HttpResponseForbidden("Staff or table session required")

    def event_stream():
        yield ": " + " " * 2048 + "\n\n"
        last_max = None
        last_alert_id = None
        last_bill_sig = None
        sent_initial = False
        while True:
            agg = Order.objects.aggregate(m=models.Max("updated_at"))
            current_max = agg["m"]
            alert_agg = (
                WaiterCall.objects.filter(status=WaiterCall.STATUS_OPEN).aggregate(
                    m=models.Max("id"), c=models.Count("id")
                )
                if is_staff
                else {"m": None, "c": 0}
            )
            current_alert_sig = (alert_agg["m"], alert_agg["c"])
            bill_req_agg = BillRequest.objects.aggregate(
                m=models.Max("updated_at"), c=models.Count("id")
            )
            bill_agg = Bill.objects.aggregate(
                m=models.Max("id"),
                c=models.Count("id"),
                paid=models.Count("id", filter=models.Q(status=Bill.STATUS_PAID)),
            )
            current_bill_sig = (
                bill_req_agg["m"],
                bill_req_agg["c"],
                bill_agg["m"],
                bill_agg["c"],
                bill_agg["paid"],
            )
            if not sent_initial:
                sent_initial = True
                last_max = current_max
                last_alert_id = current_alert_sig
                last_bill_sig = current_bill_sig
                orders = _orders_payload(is_staff, session)
                payload = {"type": "init", "orders": orders}
                if is_staff:
                    payload["alerts"] = _alerts_payload()
                    payload["bill_requests"] = _bill_requests_payload()
                    payload["unpaid_bills"] = _unpaid_bills_payload()
                yield f"data: {json.dumps(payload)}\n\n"
            elif (
                (current_max is not None and current_max != last_max)
                or (is_staff and current_alert_sig != last_alert_id)
                or current_bill_sig != last_bill_sig
            ):
                paid_increased = (
                    last_bill_sig is not None and current_bill_sig[4] > last_bill_sig[4]
                )
                last_max = current_max
                last_alert_id = current_alert_sig
                last_bill_sig = current_bill_sig
                orders = _orders_payload(is_staff, session)
                payload = {"type": "update", "orders": orders}
                if is_staff:
                    payload["alerts"] = _alerts_payload()
                    payload["bill_requests"] = _bill_requests_payload()
                    payload["unpaid_bills"] = _unpaid_bills_payload()
                    if paid_increased:
                        latest_paid = (
                            Bill.objects.filter(status=Bill.STATUS_PAID)
                            .select_related("table_session__table")
                            .order_by("-id")
                            .first()
                        )
                        if latest_paid:
                            payload["paid_event"] = {
                                "invoice_number": latest_paid.invoice_number,
                                "table_number": latest_paid.table_session.table.number,
                                "total_paise": latest_paid.total_paise,
                            }
                yield f"data: {json.dumps(payload)}\n\n"
            yield ": ping\n\n"
            time.sleep(3)

    response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response


def _unpaid_bills_payload():
    bills = Bill.objects.filter(status=Bill.STATUS_ISSUED).select_related(
        "table_session__table"
    )
    return [
        {
            "id": b.id,
            "invoice_number": b.invoice_number,
            "table_number": b.table_session.table.number,
            "total_paise": b.total_paise,
            "created_at": b.created_at.isoformat(),
        }
        for b in bills
    ]


def _bill_requests_payload():
    reqs = BillRequest.objects.filter(status=BillRequest.STATUS_OPEN).select_related(
        "table_session__table"
    )
    return [
        {
            "id": r.id,
            "table_session_id": r.table_session_id,
            "table_number": r.table_session.table.number,
            "created_at": r.created_at.isoformat(),
        }
        for r in reqs
    ]


def _alerts_payload():
    alerts = WaiterCall.objects.filter(status=WaiterCall.STATUS_OPEN).select_related(
        "table_session__table"
    )
    return [
        {
            "id": a.id,
            "table_number": a.table_session.table.number,
            "created_at": a.created_at.isoformat(),
        }
        for a in alerts
    ]


def _orders_payload(is_staff=False, session=None):
    queryset = Order.objects.select_related("table_session__table").prefetch_related(
        "items", "events__actor"
    )
    if not is_staff and session is not None:
        queryset = queryset.filter(table_session=session)
    return [
        {
            "id": o.id,
            "status": o.status,
            "table_number": o.table_session.table.number,
            "total_paise": o.total_paise,
            "note": o.note,
            "cancel_reason": o.cancel_reason,
            "created_at": o.created_at.isoformat(),
            "updated_at": o.updated_at.isoformat(),
            "items": [
                {
                    "name": i.name,
                    "quantity": i.quantity,
                    "price_paise": i.price_paise,
                    "note": i.note,
                }
                for i in o.items.all()
            ],
            "events": [
                {
                    "actor": e.actor.username if e.actor else "Customer",
                    "from_status": e.from_status,
                    "to_status": e.to_status,
                    "note": e.note,
                    "created_at": e.created_at.isoformat(),
                }
                for e in o.events.all()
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
    """Return ({menu_item_id: quantity}, {menu_item_id: note}, error_message)."""
    if not isinstance(raw_items, list) or not raw_items:
        return None, None, "Order must contain at least one item."
    if len(raw_items) > MAX_LINES:
        return None, None, f"An order can contain at most {MAX_LINES} lines."

    quantities = {}
    notes: dict[int, list[str]] = {}
    for line in raw_items:
        if not isinstance(line, dict):
            return None, None, "Each order line must be an object."
        item_id = line.get("menu_item_id")
        quantity = line.get("quantity")
        if isinstance(item_id, bool) or not isinstance(item_id, int):
            return None, None, "Each order line needs an integer menu_item_id."
        if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 1:
            return None, None, "Each order line needs a quantity of 1 or more."
        quantities[item_id] = quantities.get(item_id, 0) + quantity
        raw_note = str(line.get("note") or "").strip()[:200]
        if raw_note:
            notes.setdefault(item_id, [])
            if raw_note not in notes[item_id]:
                notes[item_id].append(raw_note)

    if any(q > MAX_QUANTITY_PER_ITEM for q in quantities.values()):
        return None, None, f"Quantity per item cannot exceed {MAX_QUANTITY_PER_ITEM}."
    merged_notes = {k: "; ".join(v)[:200] for k, v in notes.items()}
    return quantities, merged_notes, None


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

        bill_pending = (
            BillRequest.objects.filter(
                table_session=session, status=BillRequest.STATUS_OPEN
            ).exists()
            or Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .exists()
        )
        if bill_pending:
            return _error(
                "Bill already requested. Ask the counter to reopen ordering if you need more items."
            )
        orders = session.orders.select_related("table_session__table").prefetch_related(
            "items", "events__actor"
        )
        return Response(OrderSerializer(orders, many=True).data)

    def post(self, request):
        session = get_open_session(request)
        if session is None:
            return _no_session()

        bill_pending = (
            BillRequest.objects.filter(
                table_session=session, status=BillRequest.STATUS_OPEN
            ).exists()
            or Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .exists()
        )
        if bill_pending:
            return _error(
                "Bill already requested. Ask the counter to reopen ordering if you need more items."
            )

        key = (request.headers.get("Idempotency-Key") or "").strip()
        if not key or len(key) > 64:
            return _error("Idempotency-Key header is required (max 64 characters).")

        existing = Order.objects.filter(
            table_session=session, idempotency_key=key
        ).first()
        if existing is not None:
            return Response(OrderSerializer(existing).data, status=status.HTTP_200_OK)

        quantities, line_notes, problem = _parse_quantities(request.data.get("items"))
        if problem is not None:
            return _error(problem)

        order_note = str(request.data.get("note") or "").strip()[:500]

        menu_items = {
            item.id: item for item in MenuItem.objects.filter(id__in=quantities)
        }
        missing = sorted(set(quantities) - set(menu_items))
        if missing:
            return _error("Some items are no longer on the menu.", item_ids=missing)
        unavailable = [
            item.name
            for item in menu_items.values()
            if not item.is_available or item.is_archived or item.category.is_archived
        ]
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
                    table_session=session,
                    idempotency_key=key,
                    total_paise=total,
                    note=order_note,
                )
                OrderItem.objects.bulk_create(
                    [
                        OrderItem(
                            order=order,
                            menu_item=menu_items[item_id],
                            name=menu_items[item_id].name,
                            price_paise=menu_items[item_id].price_paise,
                            quantity=quantity,
                            note=line_notes.get(item_id, ""),
                        )
                        for item_id, quantity in quantities.items()
                    ]
                )
                OrderEvent.objects.create(
                    order=order,
                    from_status="",
                    to_status=Order.STATUS_PLACED,
                    note=order_note,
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

        bill_pending = (
            BillRequest.objects.filter(
                table_session=session, status=BillRequest.STATUS_OPEN
            ).exists()
            or Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .exists()
        )
        if bill_pending:
            return _error(
                "Bill already requested. Ask the counter to reopen ordering if you need more items."
            )
        order = (
            Order.objects.filter(pk=pk, table_session=session)
            .select_related("table_session__table")
            .prefetch_related("items", "events__actor")
            .first()
        )
        if order is None:
            return _error("Order not found.", status.HTTP_404_NOT_FOUND)
        return Response(OrderSerializer(order).data)


class OrderCustomerCancelView(APIView):
    """Allow a customer to cancel their own order while it is still placed."""

    def post(self, request, pk):
        session = get_open_session(request)
        if session is None:
            return _no_session()

        bill_pending = (
            BillRequest.objects.filter(
                table_session=session, status=BillRequest.STATUS_OPEN
            ).exists()
            or Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .exists()
        )
        if bill_pending:
            return _error(
                "Bill already requested. Ask the counter to reopen ordering if you need more items."
            )
        order = Order.objects.filter(pk=pk, table_session=session).first()
        if order is None:
            return _error("Order not found.", status.HTTP_404_NOT_FOUND)
        if order.status != Order.STATUS_PLACED:
            return _error("Order can only be cancelled before preparation starts.")
        order.status = Order.STATUS_CANCELLED
        order.cancel_reason = "Cancelled by customer"
        order.save(update_fields=["status", "cancel_reason", "updated_at"])
        OrderEvent.objects.create(
            order=order,
            from_status=Order.STATUS_PLACED,
            to_status=Order.STATUS_CANCELLED,
            note=order.cancel_reason,
        )
        return Response(OrderSerializer(order).data)


class WaiterCallThrottle(AnonRateThrottle):
    """Rate limit 'Call waiter' alerts per table session."""

    rate = "3/minute"

    def get_cache_key(self, request, view):
        session_id = request.COOKIES.get(SESSION_COOKIE_NAME)
        ident = session_id if session_id else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class WaiterCallCreateView(APIView):
    """Customer: send a 'Call waiter' alert to the counter."""

    throttle_classes = [WaiterCallThrottle]

    def post(self, request):
        session = get_open_session(request)
        if session is None:
            return _no_session()

        bill_pending = (
            BillRequest.objects.filter(
                table_session=session, status=BillRequest.STATUS_OPEN
            ).exists()
            or Bill.objects.filter(table_session=session)
            .exclude(status=Bill.STATUS_VOID)
            .exists()
        )
        if bill_pending:
            return _error(
                "Bill already requested. Ask the counter to reopen ordering if you need more items."
            )
        alert = WaiterCall.objects.create(table_session=session)
        session.touch()
        return Response(WaiterCallSerializer(alert).data, status=status.HTTP_201_CREATED)


class WaiterCallListView(APIView):
    """Staff-only: list open waiter calls."""

    def get(self, request):
        if not (request.user.is_authenticated and request.user.is_staff):
            return Response({"error": "Staff only"}, status=status.HTTP_403_FORBIDDEN)
        alerts = WaiterCall.objects.filter(
            status=WaiterCall.STATUS_OPEN
        ).select_related("table_session__table", "acknowledged_by")
        return Response(WaiterCallSerializer(alerts, many=True).data)


class WaiterCallAckView(APIView):
    """Staff-only: acknowledge a waiter call."""

    def post(self, request, pk):
        if not (request.user.is_authenticated and request.user.is_staff):
            return Response({"error": "Staff only"}, status=status.HTTP_403_FORBIDDEN)
        alert = get_object_or_404(WaiterCall, pk=pk)
        if alert.status == WaiterCall.STATUS_OPEN:
            alert.status = WaiterCall.STATUS_ACKNOWLEDGED
            alert.acknowledged_by = request.user
            alert.acknowledged_at = timezone.now()
            alert.save(update_fields=["status", "acknowledged_by", "acknowledged_at"])
        return Response(WaiterCallSerializer(alert).data)
