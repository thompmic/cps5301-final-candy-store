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

GOOD = {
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
    # I made this one bundle-eligible so a test can check the deal shows up.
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


def post(client, **changes):
    return client.post(URL, {**GOOD, **changes})


# --- who can see the page ---
def test_a_visitor_is_sent_to_log_in(client):
    response = client.get(URL)

    assert response.status_code == 302
    assert response["Location"].startswith(resolve_url(settings.LOGIN_URL))


# --- the cart summary ---
def test_the_page_shows_the_cart_lines_and_the_bundle_total(
    logged_in, customer, gummies, chocolate
):
    # 3 chocolate bars cost the price of 2 (3.00), plus 1 gummy (2.00).
    fill_cart(customer, (chocolate, 3), (gummies, 1))

    response = logged_in.get(URL)

    assert response.status_code == 200
    assert response.context["cart_total"] == Decimal("5.00")
    assert response.context["total_saving"] == Decimal("1.50")
    assert [line["candy"] for line in response.context["lines"]] == [
        chocolate,
        gummies,
    ]
    assert "Test Chocolate" in response.content.decode()


def test_the_page_shows_an_empty_shipping_form(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = logged_in.get(URL)

    form = response.context["form"]
    assert not form.is_bound
    assert set(form.fields) == set(GOOD)


def test_the_checkout_total_matches_the_cart_page(
    logged_in, customer, gummies, chocolate
):
    # I check both pages agree, since they now share cart_summary.
    fill_cart(customer, (chocolate, 4), (gummies, 2))

    cart_page = logged_in.get(reverse("cart:detail"))
    checkout_page = logged_in.get(URL)

    assert checkout_page.context["cart_total"] == cart_page.context["cart_total"]


# --- empty cart (US-07 criterion 6) ---
def test_a_customer_with_no_cart_is_sent_back_to_the_cart(logged_in):
    response = logged_in.get(URL)

    assert response.status_code == 302
    assert response["Location"] == reverse("cart:detail")
    assert "Your cart is empty" in str(list(get_messages(response.wsgi_request))[0])


def test_a_cart_with_no_lines_is_sent_back_to_the_cart(logged_in, customer):
    fill_cart(customer)

    response = logged_in.get(URL)

    assert response["Location"] == reverse("cart:detail")


def test_posting_with_an_empty_cart_is_sent_back_too(logged_in, customer):
    fill_cart(customer)

    response = post(logged_in)

    assert response["Location"] == reverse("cart:detail")
    assert Order.objects.count() == 0


# --- required fields ---
@pytest.mark.parametrize("field", list(GOOD))
def test_every_shipping_field_is_required(logged_in, customer, gummies, field):
    fill_cart(customer, (gummies, 1))

    response = post(logged_in, **{field: ""})

    assert response.status_code == 200
    assert field in response.context["form"].errors


def test_a_name_of_only_spaces_counts_as_blank(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = post(logged_in, shipping_name="   ")

    assert "shipping_name" in response.context["form"].errors


# --- ZIP ---
@pytest.mark.parametrize("bad_zip", ["1234", "123456", "abcde", "07083-1234", "07 83"])
def test_a_zip_that_is_not_5_digits_is_rejected(logged_in, customer, gummies, bad_zip):
    fill_cart(customer, (gummies, 1))

    response = post(logged_in, shipping_zip=bad_zip)

    assert response.context["form"].errors["shipping_zip"] == [
        "Enter a 5-digit ZIP code."
    ]


def test_a_zip_with_a_leading_zero_is_kept_as_typed(logged_in, customer, gummies):
    # NJ ZIPs start with 0, so the ZIP must stay text, not become 7083.
    fill_cart(customer, (gummies, 1))

    response = post(logged_in)

    form = response.context["form"]
    assert form.is_valid()
    assert form.cleaned_data["shipping_zip"] == "07083"


# --- state ---
def test_a_lowercase_state_is_saved_in_capitals(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = post(logged_in, shipping_state="nj")

    assert response.context["form"].cleaned_data["shipping_state"] == "NJ"


@pytest.mark.parametrize("bad_state", ["New Jersey", "N", "N1"])
def test_a_state_that_is_not_a_2_letter_code_is_rejected(
    logged_in, customer, gummies, bad_state
):
    fill_cart(customer, (gummies, 1))

    response = post(logged_in, shipping_state=bad_state)

    assert "shipping_state" in response.context["form"].errors


# --- nothing is ordered yet ---
def test_a_valid_form_does_not_place_an_order_yet(logged_in, customer, gummies):
    # Placing the order is US-07 T3 (#26), not this task.
    cart = fill_cart(customer, (gummies, 1))

    response = post(logged_in)

    assert response.status_code == 200
    assert Order.objects.count() == 0
    assert cart.items.count() == 1


# --- the way in from the cart ---
def test_the_cart_page_links_to_the_checkout(logged_in, customer, gummies):
    fill_cart(customer, (gummies, 1))

    response = logged_in.get(reverse("cart:detail"))

    assert URL in response.content.decode()


def test_an_empty_cart_page_has_no_checkout_link(logged_in):
    response = logged_in.get(reverse("cart:detail"))

    assert URL not in response.content.decode()


# --- review follow-up (Michael L, !21) ---
def test_each_customer_sees_only_their_own_cart(client, customer, gummies, chocolate):
    other = get_user_model().objects.create_user(
        username="neo", password="candy-pass-123"
    )
    fill_cart(customer, (gummies, 1))
    fill_cart(other, (chocolate, 3))

    client.force_login(customer)
    mine = client.get(URL)
    client.force_login(other)
    theirs = client.get(URL)

    assert [line["candy"] for line in mine.context["lines"]] == [gummies]
    assert mine.context["cart_total"] == Decimal("2.00")
    # 3 chocolate bars cost the price of 2 (3.00) with the bundle deal.
    assert [line["candy"] for line in theirs.context["lines"]] == [chocolate]
    assert theirs.context["cart_total"] == Decimal("3.00")
