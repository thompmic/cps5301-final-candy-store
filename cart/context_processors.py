from django.db.models import Sum

from .models import CartItem


def cart_count(request):
    """Give every template the number of items in the signed-in user's cart."""
    # I return 0 for visitors because only signed-in customers have a cart,
    # and this way I don't run a database query for them at all.
    if not request.user.is_authenticated:
        return {"cart_count": 0}

    # I add up the quantities instead of counting rows, so 5 Peanut Brittle
    # shows as 5 items and not 1. Sum gives None for an empty cart, so I
    # turn that into 0.
    total = CartItem.objects.filter(cart__user=request.user).aggregate(
        total=Sum("quantity")
    )["total"]
    return {"cart_count": total or 0}
