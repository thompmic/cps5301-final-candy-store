from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render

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
