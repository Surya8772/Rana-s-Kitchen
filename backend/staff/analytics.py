from datetime import timedelta
from zoneinfo import ZoneInfo

from django.db.models import Avg, Count, F, IntegerField, Sum
from django.db.models.functions import (
    Coalesce,
    ExtractHour,
    TruncDate,
    TruncMonth,
    TruncWeek,
)
from django.utils import timezone

from billing.models import Bill, Payment
from orders.models import Order, OrderItem

IST = ZoneInfo("Asia/Kolkata")


def get_dashboard_analytics(period: str = "daily") -> dict:
    """Compute all dashboard metrics in SQL (indexed, Asia/Kolkata aware)."""
    now_ist = timezone.localtime(timezone.now(), IST)
    today_start = now_ist.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    today_bills = Bill.objects.filter(
        status=Bill.STATUS_PAID,
        created_at__gte=today_start,
        created_at__lt=today_end,
    ).aggregate(
        revenue_paise=Coalesce(Sum("total_paise"), 0),
        bill_count=Count("id"),
        avg_bill_paise=Coalesce(Avg("total_paise", output_field=IntegerField()), 0),
    )

    today_orders = (
        Order.objects.exclude(status=Order.STATUS_CANCELLED)
        .filter(created_at__gte=today_start, created_at__lt=today_end)
        .aggregate(order_count=Count("id"))
    )

    item_qs = (
        OrderItem.objects.exclude(order__status=Order.STATUS_CANCELLED)
        .values("name")
        .annotate(
            total_qty=Coalesce(Sum("quantity"), 0),
            revenue_paise=Coalesce(Sum(F("price_paise") * F("quantity")), 0),
        )
    )
    top_items = [
        {"name": r["name"], "quantity": r["total_qty"], "revenue_paise": r["revenue_paise"]}
        for r in item_qs.order_by("-total_qty", "-revenue_paise")[:5]
    ]
    bottom_items = [
        {"name": r["name"], "quantity": r["total_qty"], "revenue_paise": r["revenue_paise"]}
        for r in item_qs.order_by("total_qty", "revenue_paise")[:5]
    ]

    revenue_by_category = [
        {
            "category": r["category"],
            "quantity": r["total_qty"],
            "revenue_paise": r["revenue_paise"],
        }
        for r in OrderItem.objects.exclude(order__status=Order.STATUS_CANCELLED)
        .values(category=Coalesce("menu_item__category__name", "name"))
        .annotate(
            total_qty=Coalesce(Sum("quantity"), 0),
            revenue_paise=Coalesce(Sum(F("price_paise") * F("quantity")), 0),
        )
        .order_by("-revenue_paise")
    ]

    peak_hours = list(
        Order.objects.exclude(status=Order.STATUS_CANCELLED)
        .annotate(hour=ExtractHour("created_at", tzinfo=IST))
        .values("hour")
        .annotate(
            order_count=Count("id"),
            revenue_paise=Coalesce(Sum("total_paise"), 0),
        )
        .order_by("hour")
    )

    payment_split = list(
        Payment.objects.filter(status=Payment.STATUS_PAID)
        .values("method")
        .annotate(
            count=Count("id"),
            amount_paise=Coalesce(Sum("amount_paise"), 0),
        )
        .order_by("-amount_paise")
    )

    paid_bills = Bill.objects.filter(status=Bill.STATUS_PAID)
    if period == "weekly":
        cutoff = today_start - timedelta(weeks=12)
        trunc_fn = TruncWeek("created_at", tzinfo=IST)
    elif period == "monthly":
        cutoff = today_start - timedelta(days=365)
        trunc_fn = TruncMonth("created_at", tzinfo=IST)
    else:
        cutoff = today_start - timedelta(days=14)
        trunc_fn = TruncDate("created_at", tzinfo=IST)

    trends_raw = (
        paid_bills.filter(created_at__gte=cutoff)
        .annotate(bucket=trunc_fn)
        .values("bucket")
        .annotate(
            bill_count=Count("id"),
            revenue_paise=Coalesce(Sum("total_paise"), 0),
        )
        .order_by("bucket")
    )
    trends = [
        {
            "period": row["bucket"].strftime("%Y-%m-%d") if row["bucket"] else "",
            "bill_count": row["bill_count"],
            "revenue_paise": row["revenue_paise"],
        }
        for row in trends_raw
    ]

    return {
        "today": {
            "revenue_paise": today_bills["revenue_paise"],
            "bill_count": today_bills["bill_count"],
            "avg_bill_paise": today_bills["avg_bill_paise"],
            "order_count": today_orders["order_count"],
        },
        "top_items": top_items,
        "bottom_items": bottom_items,
        "revenue_by_category": revenue_by_category,
        "peak_hours": peak_hours,
        "payment_split": payment_split,
        "period": period,
        "trends": trends,
    }
