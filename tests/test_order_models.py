import re
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.db.models import ProtectedError

from orders.models import Order

pytestmark = pytest.mark.django_db


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(
        username="keanu", password="candy-pass-123"
    )


def make_order(user, **extra):
    fields = {
        "user": user,
        "shipping_name": "Keanu Reeves",
        "shipping_address": "1000 Morris Ave",
        "shipping_city": "Union",
        "shipping_zip": "07083",
        "total": Decimal("12.50"),
    }
    fields.update(extra)
    return Order.objects.create(**fields)


def test_a_new_order_is_created(customer):
    order = make_order(customer)

    assert order.status == Order.Status.CREATED
    assert order.get_status_display() == "Created"


def test_an_order_number_looks_like_kc_and_eight_characters(customer):
    order = make_order(customer)

    assert re.fullmatch(r"KC-[0-9A-F]{8}", order.number)
    assert str(order) == f"Order {order.number}"


def test_every_order_gets_its_own_number(customer):
    numbers = {make_order(customer).number for _ in range(20)}

    assert len(numbers) == 20


def test_two_orders_cannot_share_a_number(customer):
    first = make_order(customer)

    with pytest.raises(IntegrityError):
        make_order(customer, number=first.number)


def test_a_customer_can_see_their_orders_newest_first(customer):
    older = make_order(customer)
    newer = make_order(customer)

    assert list(customer.orders.all()) == [newer, older]


def test_a_customer_with_orders_cannot_be_deleted(customer):
    make_order(customer)

    with pytest.raises(ProtectedError):
        customer.delete()
