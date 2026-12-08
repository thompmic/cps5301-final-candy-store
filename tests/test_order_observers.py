from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.core import mail
from django.db import transaction

from orders.models import Order

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def use_in_memory_email_backend(settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    mail.outbox = []


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(
        username="customer", email="customer@example.com"
    )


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


@pytest.mark.parametrize(
    ("old_status", "new_status"),
    [
        (Order.Status.CREATED, Order.Status.SHIPPED),
        (Order.Status.SHIPPED, Order.Status.DELIVERED),
    ],
)
def test_advancing_notifies_customer_and_records_each_status_transition(
    customer, old_status, new_status, django_capture_on_commit_callbacks
):
    order = make_order(customer, status=old_status)
    assert mail.outbox == []

    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        order.advance()
        assert mail.outbox == []

    assert len(callbacks) == 1
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == [customer.email]
    assert order.number in message.subject
    assert Order.Status(old_status).label in message.body
    assert Order.Status(new_status).label in message.body
    assert list(order.status_history.values_list("status", flat=True)) == [
        old_status,
        new_status,
    ]


def test_email_customer_skips_customer_without_email(
    customer, django_capture_on_commit_callbacks
):
    customer.email = ""
    customer.save(update_fields=["email"])

    order = make_order(customer)
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        order.advance()

    assert callbacks == []
    assert mail.outbox == []
    assert list(order.status_history.values_list("status", flat=True)) == [
        Order.Status.CREATED,
        Order.Status.SHIPPED,
    ]


def test_delivered_order_cannot_notify_or_add_history(
    customer, django_capture_on_commit_callbacks
):
    order = make_order(customer, status=Order.Status.DELIVERED)
    history_before = list(order.status_history.values_list("status", flat=True))

    with pytest.raises(ValueError, match="Cannot advance an order"):
        with django_capture_on_commit_callbacks(execute=True) as callbacks:
            order.advance()

    assert callbacks == []
    assert mail.outbox == []
    assert list(order.status_history.values_list("status", flat=True)) == history_before


def test_rolled_back_advance_discards_history_and_email(
    customer, django_capture_on_commit_callbacks
):
    order = make_order(customer)

    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        with pytest.raises(RuntimeError, match="roll back"):
            with transaction.atomic():
                order.advance()
                raise RuntimeError("roll back")

    order.refresh_from_db()
    assert callbacks == []
    assert mail.outbox == []
    assert order.status == Order.Status.CREATED
    assert list(order.status_history.values_list("status", flat=True)) == [
        Order.Status.CREATED
    ]


def test_email_failure_is_logged_after_status_and_history_commit(
    customer, django_capture_on_commit_callbacks, caplog
):
    order = make_order(customer)

    with patch("orders.observers.send_mail", side_effect=OSError("mail unavailable")):
        with caplog.at_level("ERROR", logger="django.db.backends.base"):
            with django_capture_on_commit_callbacks(execute=True):
                order.advance()

    order.refresh_from_db()
    assert order.status == Order.Status.SHIPPED
    assert list(order.status_history.values_list("status", flat=True)) == [
        Order.Status.CREATED,
        Order.Status.SHIPPED,
    ]
    assert "mail unavailable" in caplog.text
