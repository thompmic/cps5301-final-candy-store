from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CandyForm
from .models import Candy

CANDY_ILLUSTRATIONS = {
    "Chocolate Bar": "images/candies/chocolate-bar.svg",
    "Gummy Bears": "images/candies/gummy-bears.svg",
    "Peanut Brittle": "images/candies/peanut-brittle.svg",
    "Rock Candy": "images/candies/rock-candy.svg",
    "Sour Belts": "images/candies/sour-belts.svg",
    "Caramel Chews": "images/candies/caramel-chews.svg",
    "Lollipops": "images/candies/lollipops.svg",
    "Licorice Twists": "images/candies/licorice-twists.png",
}

CANDY_ACCENTS = {
    "Chocolate Bar": "#7a4937",
    "Gummy Bears": "#ce5272",
    "Peanut Brittle": "#c38a35",
    "Rock Candy": "#49a6c2",
    "Sour Belts": "#df6486",
    "Caramel Chews": "#bf812c",
    "Lollipops": "#b34e84",
    "Licorice Twists": "#9d3446",
}


def _add_illustration(candy):
    candy.illustration = CANDY_ILLUSTRATIONS.get(
        candy.name, "images/candies/generic.svg"
    )
    candy.accent_color = CANDY_ACCENTS.get(candy.name, "#bf812c")
    return candy


def home(request):
    candies = Candy.objects.all()
    for candy in candies:
        _add_illustration(candy)
    return render(request, "store/home.html", {"candies": candies})


def candy_detail(request, pk):
    candy = _add_illustration(get_object_or_404(Candy, pk=pk))
    return render(request, "store/candy_detail.html", {"candy": candy})


@login_required
def inventory(request):
    """Staff-only list of every candy and how many are in stock."""
    if not request.user.is_staff:
        raise PermissionDenied
    candies = Candy.objects.all()
    return render(request, "store/inventory.html", {"candies": candies})


@login_required
def candy_add(request):
    """Staff-only form to add a new candy to the catalog."""
    if not request.user.is_staff:
        raise PermissionDenied
    if request.method == "POST":
        form = CandyForm(request.POST)
        if form.is_valid():
            candy = form.save()
            # I added a message so staff can see the new candy was saved.
            messages.success(request, f"Added {candy.name}.")
            return redirect("store:home")
    else:
        form = CandyForm()
    return render(request, "store/candy_form.html", {"form": form})


@login_required
def candy_edit(request, pk):
    """Staff-only form to change an existing candy."""
    if not request.user.is_staff:
        raise PermissionDenied
    candy = get_object_or_404(Candy, pk=pk)
    if request.method == "POST":
        form = CandyForm(request.POST, instance=candy)
        if form.is_valid():
            form.save()
            # Same idea for edits, so staff know the change went through.
            messages.success(request, f"Saved changes to {candy.name}.")
            return redirect("store:candy_detail", pk=candy.pk)
    else:
        form = CandyForm(instance=candy)
    return render(request, "store/candy_form.html", {"form": form, "candy": candy})
