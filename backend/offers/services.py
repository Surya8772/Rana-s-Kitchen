from decimal import Decimal, ROUND_HALF_UP

from django.utils import timezone

from orders.models import Order

from .models import Offer


def compute_offer_discount_paise(offer: Offer, order_items: list, now=None) -> int:
    """Compute integer-paise discount for an Offer against a list of OrderItems."""
    if not offer.is_valid_at(now):
        return 0

    total_subtotal = sum(oi.price_paise * oi.quantity for oi in order_items)
    if total_subtotal <= 0 or total_subtotal < offer.min_order_paise:
        return 0

    item_ids = set(offer.applicable_items.values_list("id", flat=True))
    cat_ids = set(offer.applicable_categories.values_list("id", flat=True))

    if item_ids or cat_ids:
        eligible = sum(
            oi.price_paise * oi.quantity
            for oi in order_items
            if oi.menu_item_id in item_ids
            or (oi.menu_item is not None and oi.menu_item.category_id in cat_ids)
        )
    else:
        eligible = total_subtotal

    if eligible <= 0:
        return 0

    if offer.discount_type == Offer.TYPE_PERCENT:
        pct = min(100, offer.discount_value)
        discount = int(
            (Decimal(eligible) * Decimal(pct) / Decimal(100)).quantize(
                Decimal(1), rounding=ROUND_HALF_UP
            )
        )
        return min(discount, eligible)

    return min(offer.discount_value, eligible)


def best_offer_discount_for_session(session, now=None) -> tuple[int, Offer | None]:
    """Return the highest valid Offer discount in paise for a TableSession."""
    ts = now or timezone.now()
    orders = (
        session.orders.exclude(status=Order.STATUS_CANCELLED)
        .prefetch_related("items__menu_item")
    )
    order_items = [oi for order in orders for oi in order.items.all()]
    if not order_items:
        return 0, None

    active_offers = Offer.objects.filter(
        is_active=True, valid_from__lte=ts, valid_until__gte=ts
    ).prefetch_related("applicable_items", "applicable_categories")

    best_discount = 0
    best_offer = None
    for offer in active_offers:
        d = compute_offer_discount_paise(offer, order_items, now=ts)
        if d > best_discount:
            best_discount = d
            best_offer = offer
    return best_discount, best_offer
