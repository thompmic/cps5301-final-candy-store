import re
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from cart.models import Cart, CartItem
from orders.models import Order
from orders.services import place_order
from store.models import Candy

pytestmark = pytest.mark.django_db

SHIPPING = {
    "shipping_name": "Keanu Reeves",
    "shipping_address": "1000 Morris Ave",
    "shipping_city": "Union",
    "shipping_zip": "07083",
}


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(
        username="keanu", password="candy-pass-123"
    )


@pytest.fixture
def gummies():
    return Candy.objects.create(
        name="Test Gummies", description="Chewy", price=Decimal("2.00"), stock=20
    )


@pytest.fixture
def chocolate():
    # I made this one bundle-eligible so a test can check the deal counts.
    return Candy.objects.create(
        name="Test Chocolate",
        description="Milk chocolate",
        price=Decimal("1.50"),
        stock=20,
        bundle_eligible=True,
    )


def fill_cart(user, *lines):
    cart = Cart.objects.create(user=user)
    for candy, quantity in lines:
        CartItem.objects.create(cart=cart, candy=candy, quantity=quantity)
    return cart


# Criterion 1: one order with one item per cart line.
def test_placing_an_order_makes_one_order_with_an_item_per_cart_line(
    customer, gummies, chocolate
):
    fill_cart(customer, (gummies, 2), (chocolate, 1))

    order = place_order(customer, SHIPPING)

    assert Order.objects.count() == 1
    assert order.user == customer
    items = {item.candy: item for item in order.items.all()}
    assert set(items) == {gummies, chocolate}
    assert items[gummies].quantity == 2
    assert items[chocolate].quantity == 1


def test_each_item_holds_the_price_paid(customer, gummies):
    fill_cart(customer, (gummies, 2))

    order = place_order(customer, SHIPPING)

    item = order.items.get()
    assert item.price_paid == Decimal("4.00")
    assert order.total == Decimal("4.00")


def test_the_price_paid_includes_the_bundle_deal(customer, gummies, chocolate):
    # 3 chocolate bars cost the price of 2 (3.00), plus 1 gummy (2.00).
    fill_cart(customer, (chocolate, 3), (gummies, 1))

    order = place_order(customer, SHIPPING)

    assert order.items.get(candy=chocolate).price_paid == Decimal("3.00")
    assert order.total == Decimal("5.00")


def test_the_order_keeps_the_shipping_address(customer, gummies):
    fill_cart(customer, (gummies, 1))

    order = place_order(customer, SHIPPING)

    order.refresh_from_db()
    for field, value in SHIPPING.items():
        assert getattr(order, field) == value


# Criterion 2: a unique order number, and the status starts at Created.
def test_a_placed_order_has_a_kc_number_and_is_created(customer, gummies):
    fill_cart(customer, (gummies, 1))

    order = place_order(customer, SHIPPING)

    assert re.fullmatch(r"KC-[0-9A-F]{8}", order.number)
    assert order.status == Order.Status.CREATED


def test_two_orders_get_different_numbers(customer, gummies):
    # I used a second customer with their own cart, because placing an order
    # empties the cart (part 2), so the same cart can't be ordered twice.
    other = get_user_model().objects.create_user(
        username="neo", password="candy-pass-123"
    )
    fill_cart(customer, (gummies, 1))
    fill_cart(other, (gummies, 1))
    first = place_order(customer, SHIPPING)
    second = place_order(other, SHIPPING)

    assert first.number != second.number
