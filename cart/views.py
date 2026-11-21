from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from store.models import Candy

from .forms import AddToCartForm
from .models import Cart, CartItem


# I used login_required so a visitor is sent to the login page and nothing is
# added, and require_POST because adding to the cart changes data.
@login_required
@require_POST
def add_to_cart(request, candy_id):
    candy = get_object_or_404(Candy, pk=candy_id)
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
