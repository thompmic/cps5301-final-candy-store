from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.decorators.http import require_POST

from store.models import Candy

from .forms import AddToCartForm
from .models import Cart, CartItem


# I used require_POST because adding to the cart changes data.
@require_POST
def add_to_cart(request, candy_id):
    candy = get_object_or_404(Candy, pk=candy_id)
    # A visitor is sent to log in and nothing is added. I used to do this with
    # login_required, but that set "next" to this POST-only URL, so coming back
    # after logging in would hit a 405. Now "next" is the candy's page instead.
    if not request.user.is_authenticated:
        return redirect_to_login(reverse("store:candy_detail", args=[candy.pk]))
    # I create the cart the first time a customer adds something to it.
    cart, _ = Cart.objects.get_or_create(user=request.user)
    item = cart.items.filter(candy=candy).first()
    already_in_cart = item.quantity if item else 0

    form = AddToCartForm(request.POST, candy=candy, already_in_cart=already_in_cart)
    if form.is_valid():
        quantity = form.cleaned_data["quantity"]
        # I raise the quantity when the candy is already in the cart, so the
        # cart keeps one line per candy (the rule from #15).
        if item:
            item.quantity += quantity
            item.save()
        else:
            CartItem.objects.create(cart=cart, candy=candy, quantity=quantity)
        messages.success(request, f"Added {quantity} x {candy.name} to your cart.")
    else:
        for error in form.errors["quantity"]:
            messages.error(request, error)

    return redirect("store:candy_detail", pk=candy.pk)
