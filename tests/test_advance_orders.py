from datetime import timedelta
from io import StringIO
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.utils import timezone

from orders.models import Order, OrderStatusHistory

pytestmark = pytest.mark.django_db


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(username="customer")


def make_order(user, status=Order.Status.CREATED):
    return Order.objects.create(
        user=user,
        status=status,
        shipping_name="Customer",
        shipping_address="1 Main St",
        shipping_city="Union",
        shipping_state="NJ",
        shipping_zip="07083",
    )


def test_command_advances_old_orders_one_step_and_skips_delivered(customer):
    now = timezone.now()
    created = make_order(customer)
    shipped = make_order(customer, status=Order.Status.SHIPPED)
    delivered = make_order(customer, status=Order.Status.DELIVERED)
    old_statuses = OrderStatusHistory.objects.filter(order__in=[created, shipped])
    old_statuses.update(created_at=now - timedelta(minutes=11))
    OrderStatusHistory.objects.filter(order=delivered).update(
        created_at=now - timedelta(minutes=11)
    )
    output = StringIO()

    with patch(
        "orders.management.commands.advance_orders.timezone.now", return_value=now
    ):
        call_command("advance_orders", minutes=10, stdout=output)

    created.refresh_from_db()
    shipped.refresh_from_db()
    delivered.refresh_from_db()
    assert created.status == Order.Status.SHIPPED
    assert shipped.status == Order.Status.DELIVERED
    assert delivered.status == Order.Status.DELIVERED
    assert "Advanced 2 order(s)." in output.getvalue()
