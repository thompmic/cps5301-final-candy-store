import re
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from cart.models import Cart, CartItem
from orders.models import Order
from orders.services import EmptyCartError, OutOfStockError, place_order
from store.models import Candy

pytestmark = pytest.mark.django_db

SHIPPING = {
    "shipping_name": "Keanu Reeves",
    "shipping_address": "1000 Morris Ave",
    "shipping_city": "Union",
    "shipping_state": "NJ",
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


# Criterion 3: each candy's stock goes down, and the cart is emptied.
def test_placing_an_order_lowers_each_candys_stock(customer, gummies, chocolate):
    fill_cart(customer, (gummies, 2), (chocolate, 5))

    place_order(customer, SHIPPING)

    gummies.refresh_from_db()
    chocolate.refresh_from_db()
    assert gummies.stock == 18
    # I check that stock drops by every unit ordered, even the free bundle one.
    assert chocolate.stock == 15


def test_a_candy_not_in_the_cart_keeps_its_stock(customer, gummies, chocolate):
    fill_cart(customer, (gummies, 1))

    place_order(customer, SHIPPING)

    chocolate.refresh_from_db()
    assert chocolate.stock == 20


def test_placing_an_order_empties_the_cart(customer, gummies, chocolate):
    cart = fill_cart(customer, (gummies, 2), (chocolate, 1))

    order = place_order(customer, SHIPPING)

    assert cart.items.count() == 0
    # The order still has its items after the cart lines are gone.
    assert order.items.count() == 2


# Criterion 4: not enough stock means no order, no stock change, cart stays.
def test_ordering_exactly_the_stock_left_works(customer, gummies):
    # I added this edge case so the check is "more than the stock", not
    # "the same as the stock". Buying the last 20 should be fine.
    fill_cart(customer, (gummies, 20))

    place_order(customer, SHIPPING)

    gummies.refresh_from_db()
    assert gummies.stock == 0


def test_not_enough_stock_creates_no_order(customer, gummies, chocolate):
    fill_cart(customer, (gummies, 1), (chocolate, 21))

    with pytest.raises(OutOfStockError):
        place_order(customer, SHIPPING)

    assert Order.objects.count() == 0


def test_not_enough_stock_changes_no_stock(customer, gummies, chocolate):
    # The gummies line is fine on its own; it still must not lose stock.
    fill_cart(customer, (gummies, 1), (chocolate, 21))

    with pytest.raises(OutOfStockError):
        place_order(customer, SHIPPING)

    gummies.refresh_from_db()
    chocolate.refresh_from_db()
    assert gummies.stock == 20
    assert chocolate.stock == 20


def test_not_enough_stock_leaves_the_cart_alone(customer, gummies, chocolate):
    cart = fill_cart(customer, (gummies, 1), (chocolate, 21))

    with pytest.raises(OutOfStockError):
        place_order(customer, SHIPPING)

    quantities = {item.candy: item.quantity for item in cart.items.all()}
    assert quantities == {gummies: 1, chocolate: 21}


def test_the_error_says_which_candy_is_short(customer, gummies, chocolate):
    fill_cart(customer, (gummies, 1), (chocolate, 21))

    with pytest.raises(OutOfStockError) as error:
        place_order(customer, SHIPPING)

    assert str(error.value) == "Not enough stock for: Test Chocolate (only 20 left)"
    assert error.value.short == [(chocolate, 20)]
    # The gummies line had enough, so it isn't listed.
    assert gummies not in [candy for candy, _ in error.value.short]


def test_the_error_lists_every_short_candy(customer, gummies, chocolate):
    fill_cart(customer, (gummies, 25), (chocolate, 30))

    with pytest.raises(OutOfStockError) as error:
        place_order(customer, SHIPPING)

    assert {candy for candy, _ in error.value.short} == {gummies, chocolate}


# Follow-ups from Michael S's review of !19.
def test_an_empty_cart_cannot_be_ordered(customer):
    fill_cart(customer)

    with pytest.raises(EmptyCartError):
        place_order(customer, SHIPPING)

    assert Order.objects.count() == 0


def test_a_customer_with_no_cart_cannot_order(customer):
    with pytest.raises(EmptyCartError):
        place_order(customer, SHIPPING)

    assert Order.objects.count() == 0


def test_extra_shipping_keys_are_ignored(customer, gummies):
    fill_cart(customer, (gummies, 1))
    # I sneak in total and status to make sure they don't end up on the order.
    sneaky = {**SHIPPING, "total": Decimal("0.01"), "status": Order.Status.DELIVERED}

    order = place_order(customer, sneaky)

    order.refresh_from_db()
    assert order.total == Decimal("2.00")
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
