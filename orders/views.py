from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Order


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items__candy")
    return render(request, "orders/order_list.html", {"orders": orders})
