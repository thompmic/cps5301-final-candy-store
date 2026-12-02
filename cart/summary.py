"""A customer's cart lines and totals, shared by the cart page and the checkout."""

from .models import Cart
from .pricing import line_total


def cart_summary(user):
    """The lines, total and saving for this user's cart (empty if they have none)."""
    # I moved this out of cart_detail so the checkout (US-07) shows the cart
    # the same way, instead of a second copy of the pricing loop.
    cart = Cart.objects.filter(user=user).first()
    items = cart.items.select_related("candy").order_by("candy__name") if cart else []

    lines = []
    for item in items:
        candy = item.candy
        # I price each line with line_total from #21, so the bundle deal is
        # applied in one place. The saving is what the deal took off.
        total = line_total(candy, item.quantity)
        lines.append(
            {
                # I added the item id so each line's Update and Remove forms
                # know which cart line to post to (#23).
                "item_id": item.pk,
                "candy": candy,
                "quantity": item.quantity,
                "unit_price": candy.price,
                "line_total": total,
                "saving": candy.price * item.quantity - total,
            }
        )

    return {
        "lines": lines,
        "cart_total": sum(line["line_total"] for line in lines),
        "total_saving": sum(line["saving"] for line in lines),
    }
