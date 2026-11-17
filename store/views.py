from django.shortcuts import get_object_or_404, render

from .models import Candy


def home(request):
    candies = Candy.objects.all()
    return render(request, "store/home.html", {"candies": candies})


def candy_detail(request, pk):
    candy = get_object_or_404(Candy, pk=pk)
    return render(request, "store/candy_detail.html", {"candy": candy})
