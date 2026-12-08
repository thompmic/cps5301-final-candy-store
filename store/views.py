from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CandyForm
from .models import Candy


def home(request):
    candies = Candy.objects.all()
    return render(request, "store/home.html", {"candies": candies})


def candy_detail(request, pk):
    candy = get_object_or_404(Candy, pk=pk)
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
            # I added a message so staff can see the new candy was saved (#38).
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
            # Same idea for edits, so staff know the change went through (#38).
            messages.success(request, f"Saved changes to {candy.name}.")
            return redirect("store:candy_detail", pk=candy.pk)
    else:
        form = CandyForm(instance=candy)
    return render(request, "store/candy_form.html", {"form": form, "candy": candy})
