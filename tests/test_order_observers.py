import pytest
from django.contrib.auth import get_user_model
from django.core import mail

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
    customer, old_status, new_status
):
    order = make_order(customer, status=old_status)
    assert mail.outbox == []

    order.advance()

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


def test_email_customer_skips_customer_without_email(customer):
    customer.email = ""
    customer.save(update_fields=["email"])

    order = make_order(customer)
    order.advance()

    assert mail.outbox == []
    assert list(order.status_history.values_list("status", flat=True)) == [
        Order.Status.CREATED,
        Order.Status.SHIPPED,
    ]


def test_delivered_order_cannot_notify_or_add_history(customer):
    order = make_order(customer, status=Order.Status.DELIVERED)
    history_before = list(order.status_history.values_list("status", flat=True))

    with pytest.raises(ValueError, match="Cannot advance an order"):
        order.advance()

    assert mail.outbox == []
    assert list(order.status_history.values_list("status", flat=True)) == history_before
