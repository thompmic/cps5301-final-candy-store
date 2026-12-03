from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from cart.summary import cart_summary

from .forms import ShippingForm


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
        if form.is_valid():
            # US-07 T3 (#26) adds the payment and place_order here. Until
            # then, a valid form just shows the page again.
            pass
    else:
        form = ShippingForm()

    return render(request, "checkout/checkout.html", {**summary, "form": form})
