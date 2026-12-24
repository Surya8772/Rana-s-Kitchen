import csv
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from billing.models import Bill, Payment
from billing.serializers import BillSerializer
from orders.models import Order
from orders.serializers import OrderSerializer
from tables.models import TableSession

from .analytics import get_dashboard_analytics
from .models import StaffProfile
from .permissions import has_staff_role

IST = ZoneInfo("Asia/Kolkata")


def _parse_date_bounds(request):
    """Parse date_from / date_to (YYYY-MM-DD in IST) into aware datetimes."""
    df = request.query_params.get("date_from")
    dt = request.query_params.get("date_to")
    start = None
    end = None
    if df:
        try:
            start = datetime.strptime(df, "%Y-%m-%d").replace(tzinfo=IST)
        except ValueError:
            pass
    if dt:
        try:
            end = datetime.strptime(dt, "%Y-%m-%d").replace(tzinfo=IST) + timedelta(days=1)
        except ValueError:
            pass
    return start, end


def _csv_response(filename: str, headers: list[str], rows: list[list]):
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(resp)
    writer.writerow(headers)
    writer.writerows(rows)
    return resp


class AdminAnalyticsView(APIView):
    """Owner-only: SQL-aggregated dashboard analytics."""

    def get(self, request):
        if not has_staff_role(request.user, StaffProfile.ROLE_OWNER):
            return Response(
                {"error": "Owner access required."}, status=status.HTTP_403_FORBIDDEN
            )
        period = request.query_params.get("period", "daily")
        if period not in ("daily", "weekly", "monthly"):
            period = "daily"
        return Response(get_dashboard_analytics(period))


class AdminHistoryView(APIView):
    """Owner/Cashier: filtered, paginated history for orders, bills, payments, sessions + CSV export."""

    def get(self, request, kind):
        if not has_staff_role(
            request.user, StaffProfile.ROLE_OWNER, StaffProfile.ROLE_CASHIER
        ):
            return Response(
                {"error": "Owner or cashier access required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        start, end = _parse_date_bounds(request)
        table = request.query_params.get("table")
        st = request.query_params.get("status")
        method = request.query_params.get("method")
        min_amt = request.query_params.get("min_amount")
        max_amt = request.query_params.get("max_amount")
        q = (request.query_params.get("q") or "").strip()
        export_csv = request.query_params.get("export") == "csv"

        paginator = PageNumberPagination()
        paginator.page_size = 50

        if kind == "orders":
            qs = Order.objects.select_related("table_session__table").prefetch_related(
                "items", "events__actor"
            )
            if start:
                qs = qs.filter(created_at__gte=start)
            if end:
                qs = qs.filter(created_at__lt=end)
            if table and table.isdigit():
                qs = qs.filter(table_session__table__number=int(table))
            if st:
                qs = qs.filter(status=st)
            if min_amt and min_amt.isdigit():
                qs = qs.filter(total_paise__gte=int(min_amt))
            if max_amt and max_amt.isdigit():
                qs = qs.filter(total_paise__lte=int(max_amt))
            if q and q.isdigit():
                qs = qs.filter(id=int(q))
            qs = qs.order_by("-created_at")

            if export_csv:
                rows = [
                    [
                        o.id,
                        o.table_session.table.number,
                        o.status,
                        o.payment_status,
                        o.total_paise,
                        o.created_at.isoformat(),
                    ]
                    for o in qs
                ]
                return _csv_response(
                    "orders.csv",
                    ["id", "table", "status", "payment_status", "total_paise", "created_at"],
                    rows,
                )

            page = paginator.paginate_queryset(qs, request)
            return paginator.get_paginated_response(OrderSerializer(page, many=True).data)

        if kind == "bills":
            qs = Bill.objects.select_related("table_session__table").prefetch_related(
                "lines", "payments", "deliveries"
            )
            if start:
                qs = qs.filter(created_at__gte=start)
            if end:
                qs = qs.filter(created_at__lt=end)
            if table and table.isdigit():
                qs = qs.filter(table_session__table__number=int(table))
            if st:
                qs = qs.filter(status=st)
            if method:
                qs = qs.filter(payments__method=method, payments__status=Payment.STATUS_PAID).distinct()
            if min_amt and min_amt.isdigit():
                qs = qs.filter(total_paise__gte=int(min_amt))
            if max_amt and max_amt.isdigit():
                qs = qs.filter(total_paise__lte=int(max_amt))
            if q:
                qs = qs.filter(invoice_number__icontains=q)
            qs = qs.order_by("-created_at")

            if export_csv:
                rows = [
                    [
                        b.invoice_number,
                        b.table_session.table.number,
                        b.status,
                        b.subtotal_paise,
                        b.cgst_paise,
                        b.sgst_paise,
                        b.total_paise,
                        b.created_at.isoformat(),
                    ]
                    for b in qs
                ]
                return _csv_response(
                    "bills.csv",
                    [
                        "invoice_number",
                        "table",
                        "status",
                        "subtotal_paise",
                        "cgst_paise",
                        "sgst_paise",
                        "total_paise",
                        "created_at",
                    ],
                    rows,
                )

            page = paginator.paginate_queryset(qs, request)
            return paginator.get_paginated_response(BillSerializer(page, many=True).data)

        if kind == "payments":
            qs = Payment.objects.select_related("bill__table_session__table", "recorded_by")
            if start:
                qs = qs.filter(created_at__gte=start)
            if end:
                qs = qs.filter(created_at__lt=end)
            if table and table.isdigit():
                qs = qs.filter(bill__table_session__table__number=int(table))
            if st:
                qs = qs.filter(status=st)
            if method:
                qs = qs.filter(method=method)
            if min_amt and min_amt.isdigit():
                qs = qs.filter(amount_paise__gte=int(min_amt))
            if max_amt and max_amt.isdigit():
                qs = qs.filter(amount_paise__lte=int(max_amt))
            if q:
                qs = qs.filter(bill__invoice_number__icontains=q)
            qs = qs.order_by("-created_at")

            if export_csv:
                rows = [
                    [
                        p.id,
                        p.bill.invoice_number,
                        p.bill.table_session.table.number,
                        p.method,
                        p.status,
                        p.amount_paise,
                        p.paid_at.isoformat() if p.paid_at else "",
                    ]
                    for p in qs
                ]
                return _csv_response(
                    "payments.csv",
                    ["id", "invoice_number", "table", "method", "status", "amount_paise", "paid_at"],
                    rows,
                )

            page = paginator.paginate_queryset(qs, request)
            data = [
                {
                    "id": p.id,
                    "bill_id": p.bill_id,
                    "invoice_number": p.bill.invoice_number,
                    "table_number": p.bill.table_session.table.number,
                    "method": p.method,
                    "status": p.status,
                    "amount_paise": p.amount_paise,
                    "paid_at": p.paid_at.isoformat() if p.paid_at else None,
                    "created_at": p.created_at.isoformat(),
                }
                for p in page
            ]
            return paginator.get_paginated_response(data)

        if kind == "sessions":
            qs = TableSession.objects.select_related("table")
            if start:
                qs = qs.filter(created_at__gte=start)
            if end:
                qs = qs.filter(created_at__lt=end)
            if table and table.isdigit():
                qs = qs.filter(table__number=int(table))
            if st:
                qs = qs.filter(status=st)
            qs = qs.order_by("-created_at")

            if export_csv:
                rows = [
                    [
                        s.id,
                        s.table.number,
                        s.status,
                        s.created_at.isoformat(),
                        s.closed_at.isoformat() if s.closed_at else "",
                    ]
                    for s in qs
                ]
                return _csv_response(
                    "sessions.csv",
                    ["id", "table", "status", "created_at", "closed_at"],
                    rows,
                )

            page = paginator.paginate_queryset(qs, request)
            data = [
                {
                    "id": s.id,
                    "table_number": s.table.number,
                    "status": s.status,
                    "created_at": s.created_at.isoformat(),
                    "closed_at": s.closed_at.isoformat() if s.closed_at else None,
                }
                for s in page
            ]
            return paginator.get_paginated_response(data)

        return Response({"error": "Unknown history type."}, status=status.HTTP_404_NOT_FOUND)


class AdminOrderDetailView(APIView):
    """Owner/Cashier: drill into one order with its event log."""

    def get(self, request, pk):
        if not has_staff_role(
            request.user, StaffProfile.ROLE_OWNER, StaffProfile.ROLE_CASHIER
        ):
            return Response(
                {"error": "Owner or cashier access required."},
                status=status.HTTP_403_FORBIDDEN,
            )
        order = get_object_or_404(
            Order.objects.select_related("table_session__table").prefetch_related(
                "items", "events__actor"
            ),
            pk=pk,
        )
        return Response(OrderSerializer(order).data)


class AdminBillDetailView(APIView):
    """Owner/Cashier: drill into one bill with lines, payments, and deliveries."""

    def get(self, request, pk):
        if not has_staff_role(
            request.user, StaffProfile.ROLE_OWNER, StaffProfile.ROLE_CASHIER
        ):
            return Response(
                {"error": "Owner or cashier access required."},
                status=status.HTTP_403_FORBIDDEN,
            )
        bill = get_object_or_404(
            Bill.objects.select_related("table_session__table").prefetch_related(
                "lines", "payments", "deliveries"
            ),
            pk=pk,
        )
        return Response(BillSerializer(bill).data)
