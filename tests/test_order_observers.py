import pytest
from django.contrib.auth import get_user_model
from django.core import mail

from orders.models import Order
from orders.observers import EmailCustomer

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


def make_order(user):
    return Order.objects.create(
        user=user,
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
def test_email_customer_notifies_for_each_status_transition(
    customer, old_status, new_status
):
    order = make_order(customer)

    EmailCustomer().status_changed(order, old_status, new_status)

    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == [customer.email]
    assert order.number in message.subject
    assert Order.Status(old_status).label in message.body
    assert Order.Status(new_status).label in message.body


def test_email_customer_skips_customer_without_email(customer):
    customer.email = ""
    customer.save(update_fields=["email"])

    EmailCustomer().status_changed(
        make_order(customer), Order.Status.CREATED, Order.Status.SHIPPED
    )

    assert mail.outbox == []
