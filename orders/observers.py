from abc import ABC, abstractmethod

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from .models import Order, OrderStatusHistory


class OrderObserver(ABC):
    @abstractmethod
    def status_changed(self, order, old_status, new_status): ...


class EmailCustomer(OrderObserver):
    def status_changed(self, order, old_status, new_status):
        if not order.user.email:
            return

        transaction.on_commit(
            lambda: send_mail(
                subject=f"Order {order.number} status update",
                message=(
                    f"Your order {order.number} changed from "
                    f"{Order.Status(old_status).label} to "
                    f"{Order.Status(new_status).label}."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[order.user.email],
                fail_silently=False,
            ),
            robust=True,
        )


class RecordStatusChange(OrderObserver):
    def status_changed(self, order, old_status, new_status):
        OrderStatusHistory.objects.create(order=order, status=new_status)


def notify_order_status_changed(order, old_status, new_status):
    for observer in (RecordStatusChange(), EmailCustomer()):
        observer.status_changed(order, old_status, new_status)
