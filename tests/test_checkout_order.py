from decimal import Decimal

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.shortcuts import resolve_url
from django.urls import reverse

from cart.models import Cart, CartItem
from orders.models import Order
from store.models import Candy

pytestmark = pytest.mark.django_db

URL = reverse("checkout:checkout")

SHIPPING = {
    "shipping_name": "Keanu Reeves",
    "shipping_address": "1000 Morris Ave",
    "shipping_city": "Union",
    "shipping_state": "NJ",
    "shipping_zip": "07083",
}
CARD = {"payment_method": "card", "card_number": "4242 4242 4242 4242"}
DECLINED_CARD = {"payment_method": "card", "card_number": "4000 0000 0000 0002"}
GIFT_CARD = {"payment_method": "gift_card", "gift_card_code": "KC-GIFT-50"}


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
    return Candy.objects.create(
        name="Test Chocolate",
        description="Milk chocolate",
        price=Decimal("1.50"),
        stock=20,
        bundle_eligible=True,
    )


@pytest.fixture
def logged_in(client, customer):
    client.force_login(customer)
    return client


def fill_cart(user, *lines):
    cart = Cart.objects.create(user=user)
    for candy, quantity in lines:
        CartItem.objects.create(cart=cart, candy=candy, quantity=quantity)
    return cart


def checkout(client, payment, **changes):
    return client.post(URL, {**SHIPPING, **payment, **changes})


def first_message(response):
    return str(list(get_messages(response.wsgi_request))[0])


# --- success ---
def test_paying_by_card_places_the_order_and_shows_the_confirmation(
    logged_in, customer, gummies, chocolate
):
    # 3 chocolate bars cost the price of 2 (3.00), plus 1 gummy (2.00).
    fill_cart(customer, (chocolate, 3), (gummies, 1))

    response = checkout(logged_in, CARD)

    order = Order.objects.get()
    assert response.status_code == 302
    assert response["Location"] == reverse("checkout:confirmation", args=[order.number])
    assert order.user == customer
    assert order.total == Decimal("5.00")
    assert order.shipping_state == "NJ"


def test_paying_by_gift_card_places_the_order(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 2))

    response = checkout(logged_in, GIFT_CARD)

    assert response.status_code == 302
    assert Order.objects.count() == 1


def test_a_placed_order_empties_the_cart_and_lowers_the_stock(
    logged_in, customer, gummies
):
    cart = fill_cart(customer, (gummies, 3))

    checkout(logged_in, CARD)

    gummies.refresh_from_db()
    assert cart.items.count() == 0
    assert gummies.stock == 17


def test_the_confirmation_page_shows_the_order(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 2))

    response = checkout(logged_in, CARD, shipping_state="nj")
    page = logged_in.get(response["Location"])

    order = Order.objects.get()
    content = page.content.decode()
    assert page.status_code == 200
    assert page.context["order"] == order
    assert order.number in content
    assert "Test Gummies" in content
    assert "Union, NJ 07083" in content


def test_the_confirmation_says_how_it_was_paid(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = checkout(logged_in, CARD)

    message = first_message(response)
    assert message == "Paid $2.00 with card ending in 4242."


# --- declined (US-07 criterion 5): no order, nothing changes ---
def test_the_declined_test_card_places_no_order(logged_in, customer, gummies):
    cart = fill_cart(customer, (gummies, 2))

    response = checkout(logged_in, DECLINED_CARD)

    gummies.refresh_from_db()
    assert response.status_code == 200
    assert "Payment declined" in response.context["payment_form"].non_field_errors()
    assert Order.objects.count() == 0
    assert cart.items.count() == 1
    assert gummies.stock == 20


def test_a_declined_gift_card_undoes_the_order_stock_and_cart(
    logged_in, customer, gummies
):
    # KC-GIFT-10 only has 10.00 left, and 6 gummies cost 12.00. place_order
    # runs first, so this checks that the decline really rolls it back.
    cart = fill_cart(customer, (gummies, 6))

    response = checkout(
        logged_in, {"payment_method": "gift_card", "gift_card_code": "KC-GIFT-10"}
    )

    gummies.refresh_from_db()
    assert response.status_code == 200
    assert Order.objects.count() == 0
    assert gummies.stock == 20
    quantities = {item.candy: item.quantity for item in cart.items.all()}
    assert quantities == {gummies: 6}


def test_a_declined_payment_keeps_what_the_customer_typed(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = checkout(logged_in, DECLINED_CARD)

    assert response.context["form"].cleaned_data["shipping_city"] == "Union"


# --- out of stock ---
def test_out_of_stock_places_no_order_and_goes_back_to_the_cart(
    logged_in, customer, gummies
):
    # The cart lines are made directly, so the cart can ask for more than
    # the stock (as if someone else bought them after it was filled).
    fill_cart(customer, (gummies, 21))

    response = checkout(logged_in, CARD)

    gummies.refresh_from_db()
    assert response["Location"] == reverse("cart:detail")
    assert first_message(response).startswith("Not enough stock for: Test Gummies")
    assert Order.objects.count() == 0
    assert gummies.stock == 20


# --- the payment form ---
def test_a_payment_method_must_be_picked(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = logged_in.post(URL, SHIPPING)

    assert "payment_method" in response.context["payment_form"].errors
    assert Order.objects.count() == 0


def test_card_needs_a_card_number(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = checkout(logged_in, {"payment_method": "card"})

    assert response.context["payment_form"].errors["card_number"] == [
        "Enter your card number."
    ]


def test_gift_card_needs_a_code(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = checkout(logged_in, {"payment_method": "gift_card"})

    assert response.context["payment_form"].errors["gift_card_code"] == [
        "Enter your gift card code."
    ]


def test_a_card_number_that_is_not_valid_places_no_order(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = checkout(logged_in, {"payment_method": "card", "card_number": "1234"})

    errors = response.context["payment_form"].non_field_errors()
    assert "Card number is not valid." in errors
    assert Order.objects.count() == 0


def test_shipping_and_payment_errors_show_together(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = logged_in.post(URL, {**SHIPPING, "shipping_zip": "123"})

    assert "shipping_zip" in response.context["form"].errors
    assert "payment_method" in response.context["payment_form"].errors


# --- who can see a confirmation ---
def test_a_visitor_is_sent_to_log_in_from_a_confirmation(client):
    response = client.get(reverse("checkout:confirmation", args=["KC-00000000"]))

    assert response.status_code == 302
    assert response["Location"].startswith(resolve_url(settings.LOGIN_URL))


def test_someone_elses_order_is_a_404(logged_in):
    other = get_user_model().objects.create_user(
        username="neo", password="candy-pass-123"
    )
    order = Order.objects.create(user=other, total=Decimal("2.00"), **SHIPPING)

    response = logged_in.get(reverse("checkout:confirmation", args=[order.number]))

    assert response.status_code == 404
