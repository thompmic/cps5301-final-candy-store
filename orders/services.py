"""Turning a customer's cart into an order (US-06)."""

from django.db import transaction
from django.db.models import F

from cart.models import Cart
from cart.pricing import line_total
from store.models import Candy

from .models import Order, OrderItem

# The only Order fields the checkout gets to fill in.
# I added shipping_state so the state from the checkout form (#28) is saved.
SHIPPING_FIELDS = (
    "shipping_name",
    "shipping_address",
    "shipping_city",
    "shipping_state",
    "shipping_zip",
)


class EmptyCartError(Exception):
    """Raised when someone tries to place an order with nothing in their cart."""


class OutOfStockError(Exception):
    """Raised when a cart asks for more of a candy than the store has."""

    # I kept the list of short candies on the error so the checkout page can
    # show them however it wants, and the message already reads well as-is.
    def __init__(self, short):
        # short is a list of (candy, how many are left) pairs.
        self.short = short
        names = ", ".join(f"{candy.name} (only {left} left)" for candy, left in short)
        super().__init__(f"Not enough stock for: {names}")


# I put this in a service function instead of a view because Michael S's
# checkout (US-07 T3) needs to call it, and it's easier to test on its own.
# shipping is a dict with the five shipping fields on Order: shipping_name,
# shipping_address, shipping_city, shipping_state and shipping_zip. The
# checkout form's cleaned_data has exactly these keys.
@transaction.atomic
def place_order(user, shipping):
    """Make one order from the user's cart and return it."""
    # I wrapped the whole thing in transaction.atomic so the order and its
    # items are saved together. If anything fails partway, nothing is kept.
    # I use filter().first() instead of get() so a customer who never had a
    # cart gets the same EmptyCartError as one whose cart is empty.
    cart = Cart.objects.filter(user=user).first()
    # I wrapped this in list() so the cart lines are read once, up front.
    # Otherwise the loop would read them lazily while the order is changing.
    items = (
        list(cart.items.select_related("candy").order_by("candy__name")) if cart else []
    )
    # Michael S suggested this in his review of !19: an empty cart shouldn't
    # turn into an order with no items and a $0 total.
    if not items:
        raise EmptyCartError("Your cart is empty.")

    # I check every line's stock BEFORE saving anything, so a short candy
    # means no order, no stock change, and the cart is left alone (#10).
    # select_for_update locks these candy rows until the order is done, so
    # another order can't take the last ones between this check and the
    # stock update below.
    stock = dict(
        Candy.objects.select_for_update()
        .filter(pk__in=[item.candy_id for item in items])
        # Michael S's nit from !19: locking the rows in the same order (by
        # pk) every time means two orders can't each hold a lock the other
        # one is waiting on, which is a deadlock on Postgres.
        .order_by("pk")
        .values_list("pk", "stock")
    )
    # I collect every short candy instead of stopping at the first one, so
    # the customer can fix their whole cart in one go.
    short = [
        (item.candy, stock[item.candy_id])
        for item in items
        if item.quantity > stock[item.candy_id]
    ]
    if short:
        raise OutOfStockError(short)

    # Michael S also pointed out that **shipping would save any extra keys,
    # like total or status. I only take the four shipping fields now, so the
    # caller can't set anything else on the order by accident.
    order = Order.objects.create(
        user=user, **{field: shipping[field] for field in SHIPPING_FIELDS}
    )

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

        # I lower the stock with F() so the database does the subtraction
        # itself. That way two orders at the same moment can't both read the
        # old stock and each write back their own number.
        Candy.objects.filter(pk=item.candy.pk).update(stock=F("stock") - item.quantity)

    # I save the total once at the end, after every line has been priced.
    order.total = total
    order.save(update_fields=["total"])

    # I delete the cart's lines but keep the Cart itself, the same as when a
    # customer removes every line by hand. The next add_to_cart reuses it.
    cart.items.all().delete()
    return order
