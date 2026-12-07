from abc import ABC, abstractmethod

from django.conf import settings
from django.core.mail import send_mail

from .models import Order


class OrderObserver(ABC):
    @abstractmethod
    def status_changed(self, order, old_status, new_status): ...


class EmailCustomer(OrderObserver):
    def status_changed(self, order, old_status, new_status):
        if not order.user.email:
            return

        send_mail(
            subject=f"Order {order.number} status update",
            message=(
                f"Your order {order.number} changed from "
                f"{Order.Status(old_status).label} to "
                f"{Order.Status(new_status).label}."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.user.email],
            fail_silently=False,
        )
