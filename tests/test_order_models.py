import re
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.db.models import ProtectedError

from orders.models import Order, OrderItem, OrderStatusHistory
from store.models import Candy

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


@pytest.mark.parametrize(
    ("current_status", "next_status"),
    [
        (Order.Status.CREATED, Order.Status.SHIPPED),
        (Order.Status.SHIPPED, Order.Status.DELIVERED),
    ],
)
def test_advancing_an_order_moves_it_to_the_next_status(
    customer, current_status, next_status
):
    order = make_order(customer, status=current_status)

    order.advance()

    assert order.status == next_status
    order.refresh_from_db()
    assert order.status == next_status
    assert list(order.status_history.values_list("status", flat=True)) == [
        current_status,
        next_status,
    ]


def test_a_delivered_order_cannot_be_advanced(customer):
    order = make_order(customer, status=Order.Status.DELIVERED)

    with pytest.raises(ValueError, match="Cannot advance an order"):
        order.advance()

    order.refresh_from_db()
    assert order.status == Order.Status.DELIVERED


def test_a_new_order_gets_an_initial_status_history_entry(customer):
    order = make_order(customer)

    history = list(order.status_history.all())

    assert len(history) == 1
    assert isinstance(history[0], OrderStatusHistory)
    assert history[0].status == Order.Status.CREATED
    assert history[0].get_status_display() == "Created"


def test_saving_a_status_change_appends_to_order_history(customer):
    order = make_order(customer)
    order.status = Order.Status.SHIPPED
    order.save()

    assert list(order.status_history.values_list("status", flat=True)) == [
        Order.Status.CREATED,
        Order.Status.SHIPPED,
    ]

    order.shipping_city = "New York"
    order.save(update_fields=["shipping_city"])

    assert order.status_history.count() == 2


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


@pytest.fixture
def candy():
    return Candy.objects.create(
        name="Test Gummy Worms", description="Chewy.", price=Decimal("2.50"), stock=10
    )


def test_items_belong_to_their_order(customer, candy):
    order = make_order(customer)
    other_order = make_order(customer)
    item = OrderItem.objects.create(
        order=order, candy=candy, quantity=3, price_paid=Decimal("5.00")
    )

    assert list(order.items.all()) == [item]
    assert other_order.items.count() == 0
    assert str(item) == "3 x Test Gummy Worms"


def test_an_item_keeps_the_price_paid_after_the_candy_price_changes(customer, candy):
    order = make_order(customer)
    item = OrderItem.objects.create(
        order=order, candy=candy, quantity=3, price_paid=Decimal("5.00")
    )

    candy.price = Decimal("9.99")
    candy.save()
    item.refresh_from_db()

    assert item.price_paid == Decimal("5.00")


def test_deleting_an_order_deletes_its_items(customer, candy):
    order = make_order(customer)
    OrderItem.objects.create(
        order=order, candy=candy, quantity=1, price_paid=Decimal("2.50")
    )

    order.delete()

    assert OrderItem.objects.count() == 0


def test_a_candy_that_was_ordered_cannot_be_deleted(customer, candy):
    order = make_order(customer)
    OrderItem.objects.create(
        order=order, candy=candy, quantity=1, price_paid=Decimal("2.50")
    )

    with pytest.raises(ProtectedError):
        candy.delete()
