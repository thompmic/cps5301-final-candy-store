from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from cart.summary import cart_summary
from orders.models import Order
from orders.services import EmptyCartError, OutOfStockError, place_order

from .forms import PaymentForm, ShippingForm


class PaymentDeclined(Exception):
    """Raised inside the order transaction so a declined payment undoes it."""

    def __init__(self, result):
        self.result = result
        super().__init__(result.message)


def _place_and_pay(user, shipping, method):
    """Place the order and pay for it, all or nothing."""
    # I place the order first and pay second, both in one transaction:
    # - out of stock: place_order raises before anything is charged.
    # - declined: PaymentDeclined rolls back the order, the stock and the
    #   cart, so it's as if the customer never clicked the button.
    with transaction.atomic():
        order = place_order(user, shipping)
        result = method.pay(order.total)
        if not result.approved:
            raise PaymentDeclined(result)
    return order, result


# I used login_required because only a signed-in customer has a cart. The page
# is a GET, so coming back to it after logging in works (same as cart_detail).
@login_required
@require_http_methods(["GET", "POST"])
def checkout(request):
    # I use the same summary as the cart page, so the checkout shows exactly
    # the lines and bundle-deal total the customer just saw in their cart.
    summary = cart_summary(request.user)

    # An empty cart can't be checked out (US-07 criterion 6). I check it on
    # POST too, so posting the form directly can't get past it.
    if not summary["lines"]:
        messages.error(
            request, "Your cart is empty. Add some candy before checking out."
        )
        return redirect("cart:detail")

    if request.method == "POST":
        form = ShippingForm(request.POST)
        payment_form = PaymentForm(request.POST)
        # I validate both forms first (no "and" shortcut), so the customer
        # sees every mistake at once, not the payment ones only after fixing
        # the shipping ones.
        shipping_ok = form.is_valid()
        payment_ok = payment_form.is_valid()
        if shipping_ok and payment_ok:
            try:
                order, result = _place_and_pay(
                    request.user, form.cleaned_data, payment_form.strategy()
                )
            except PaymentDeclined as declined:
                # The customer stays on the page with what they typed, and
                # the cart is unchanged (US-07 criterion 5).
                payment_form.add_error(None, declined.result.message)
            except OutOfStockError as error:
                # The cart page is where they can lower the quantities.
                messages.error(request, str(error))
                return redirect("cart:detail")
            except EmptyCartError as error:
                messages.error(request, str(error))
                return redirect("cart:detail")
            else:
                messages.success(request, result.message)
                return redirect("checkout:confirmation", number=order.number)
    else:
        form = ShippingForm()
        payment_form = PaymentForm()

    return render(
        request,
        "checkout/checkout.html",
        {**summary, "form": form, "payment_form": payment_form},
    )


@login_required
def confirmation(request, number):
    # I look the order up through the customer, so someone else's order
    # number is a 404 and they can't tell whether that order exists.
    order = get_object_or_404(
        Order.objects.prefetch_related("items__candy"),
        number=number,
        user=request.user,
    )
    return render(request, "checkout/confirmation.html", {"order": order})
