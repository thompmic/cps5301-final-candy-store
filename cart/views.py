from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from store.models import Candy

from .forms import AddToCartForm
from .models import Cart, CartItem
from .pricing import line_total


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


# I used require_POST because changing a quantity changes data.
@require_POST
def update_cart_item(request, item_id):
    # Same visitor handling as remove_from_cart: log in, then back to the cart.
    if not request.user.is_authenticated:
        return redirect_to_login(reverse("cart:detail"))
    # Same owner check as remove_from_cart: someone else's line is a 404.
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)

    # I reuse AddToCartForm with already_in_cart=0, because here the number is
    # the new quantity, not an amount to add on top. That way the min of 1 and
    # the stock check are the same rules as adding to the cart.
    form = AddToCartForm(request.POST, candy=item.candy, already_in_cart=0)
    if form.is_valid():
        item.quantity = form.cleaned_data["quantity"]
        item.save()
        messages.success(
            request, f"Updated {item.candy.name} to {item.quantity} in your cart."
        )
    else:
        for error in form.errors["quantity"]:
            messages.error(request, error)

    return redirect("cart:detail")


# I used require_POST because removing a line changes data, the same as adding.
@require_POST
def remove_from_cart(request, item_id):
    # A visitor has no cart, so I send them to log in and come back to the cart
    # page. I didn't use login_required for the same 405 reason as add_to_cart.
    if not request.user.is_authenticated:
        return redirect_to_login(reverse("cart:detail"))
    # I look the line up through the customer's own cart, so someone else's
    # item id gives a 404 and they can't tell whether that line exists.
    item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    name = item.candy.name
    item.delete()
    messages.success(request, f"Removed {name} from your cart.")
    return redirect("cart:detail")


# I used login_required here because the cart belongs to a signed-in
# customer. This page is a GET, so coming back to it after logging in works.
@login_required
def cart_detail(request):
    cart = Cart.objects.filter(user=request.user).first()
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

    return render(
        request,
        "cart/cart_detail.html",
        {
            "lines": lines,
            "cart_total": sum(line["line_total"] for line in lines),
            "total_saving": sum(line["saving"] for line in lines),
        },
    )
