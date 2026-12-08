from datetime import timedelta
from io import StringIO
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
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


def test_order_at_age_cutoff_is_not_yet_eligible(customer):
    now = timezone.now()
    order = make_order(customer)
    OrderStatusHistory.objects.filter(order=order).update(
        created_at=now - timedelta(minutes=10)
    )

    with patch(
        "orders.management.commands.advance_orders.timezone.now", return_value=now
    ):
        call_command("advance_orders", minutes=10)

    order.refresh_from_db()
    assert order.status == Order.Status.CREATED


def test_old_order_does_not_advance_when_current_status_is_recent(customer):
    now = timezone.now()
    order = make_order(customer)
    Order.objects.filter(pk=order.pk).update(created_at=now - timedelta(days=1))
    OrderStatusHistory.objects.filter(order=order).update(
        created_at=now - timedelta(minutes=9)
    )

    with patch(
        "orders.management.commands.advance_orders.timezone.now", return_value=now
    ):
        call_command("advance_orders", minutes=10)

    order.refresh_from_db()
    assert order.status == Order.Status.CREATED


def test_uses_latest_entry_when_order_has_multiple_status_history_entries(customer):
    now = timezone.now()
    order = make_order(customer)
    order.advance()
    order.status_history.filter(status=Order.Status.CREATED).update(
        created_at=now - timedelta(days=1)
    )
    order.status_history.filter(status=Order.Status.SHIPPED).update(
        created_at=now - timedelta(minutes=9)
    )

    with patch(
        "orders.management.commands.advance_orders.timezone.now", return_value=now
    ):
        call_command("advance_orders", minutes=10)

    order.refresh_from_db()
    assert order.status == Order.Status.SHIPPED


def test_zero_minutes_advances_an_order_once(customer):
    order = make_order(customer)

    call_command("advance_orders", minutes=0)

    order.refresh_from_db()
    assert order.status == Order.Status.SHIPPED


def test_each_invocation_advances_at_most_one_status(customer):
    now = timezone.now()
    order = make_order(customer)
    OrderStatusHistory.objects.filter(order=order).update(
        created_at=now - timedelta(minutes=6)
    )

    with patch(
        "orders.management.commands.advance_orders.timezone.now", return_value=now
    ):
        call_command("advance_orders", minutes=5)

    order.refresh_from_db()
    assert order.status == Order.Status.SHIPPED

    later = now + timedelta(minutes=6)
    with patch(
        "orders.management.commands.advance_orders.timezone.now", return_value=later
    ):
        call_command("advance_orders", minutes=5)

    order.refresh_from_db()
    assert order.status == Order.Status.DELIVERED
    assert list(order.status_history.values_list("status", flat=True)) == [
        Order.Status.CREATED,
        Order.Status.SHIPPED,
        Order.Status.DELIVERED,
    ]


def test_negative_minutes_are_rejected():
    with pytest.raises(CommandError, match="zero or greater"):
        call_command("advance_orders", minutes=-1)
