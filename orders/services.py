"""Turning a customer's cart into an order (US-06)."""

from django.db import transaction

from cart.models import Cart
from cart.pricing import line_total

from .models import Order, OrderItem


# I put this in a service function instead of a view because Michael S's
# checkout (US-07 T3) needs to call it, and it's easier to test on its own.
# shipping is a dict with the four shipping fields on Order: shipping_name,
# shipping_address, shipping_city and shipping_zip.
@transaction.atomic
def place_order(user, shipping):
    """Make one order from the user's cart and return it."""
    # I wrapped the whole thing in transaction.atomic so the order and its
    # items are saved together. If anything fails partway, nothing is kept.
    cart = Cart.objects.get(user=user)
    items = cart.items.select_related("candy").order_by("candy__name")

    order = Order.objects.create(user=user, **shipping)

    total = 0
    for item in items:
        # I price each line with line_total, the same as the cart page, so
        # the bundle deal counts and the order matches what the cart showed.
        paid = line_total(item.candy, item.quantity)
        OrderItem.objects.create(
            order=order,
            candy=item.candy,
            quantity=item.quantity,
            price_paid=paid,
        )
        total += paid

    # I save the total once at the end, after every line has been priced.
    order.total = total
    order.save(update_fields=["total"])
    return order
