from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from .models import Order


@login_required
def order_detail(request, number):
    order = get_object_or_404(
        Order.objects.filter(user=request.user).prefetch_related(
            "items__candy", "status_history"
        ),
        number=number,
    )
    return render(request, "orders/order_detail.html", {"order": order})


@login_required
def order_list(request):
    orders = Order.objects.filter(user=request.user).prefetch_related("items__candy")
    return render(request, "orders/order_list.html", {"orders": orders})
