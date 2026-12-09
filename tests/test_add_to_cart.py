import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from cart.models import CartItem
from store.models import Candy

pytestmark = pytest.mark.django_db


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(
        username="keanu", password="candy-pass-123"
    )


@pytest.fixture
def logged_in(client, customer):
    client.force_login(customer)
    return client


@pytest.fixture
def brittle():
    # Peanut Brittle has 40 in stock in the seeded catalog.
    return Candy.objects.get(name="Peanut Brittle")


def add(client, candy, quantity):
    return client.post(reverse("cart:add", args=[candy.pk]), {"quantity": quantity})


def test_adding_a_candy_puts_it_in_the_cart(logged_in, customer, brittle):
    response = add(logged_in, brittle, 3)

    assert response.status_code == 302
    item = CartItem.objects.get(cart__user=customer, candy=brittle)
    assert item.quantity == 3


def test_adding_the_same_candy_again_raises_the_quantity(logged_in, brittle):
    add(logged_in, brittle, 3)
    add(logged_in, brittle, 2)

    item = CartItem.objects.get(candy=brittle)
    assert item.quantity == 5
    assert CartItem.objects.count() == 1


def test_a_visitor_is_sent_to_log_in_and_nothing_is_added(client, brittle):
    response = add(client, brittle, 1)

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url
    assert CartItem.objects.count() == 0


def test_a_visitor_comes_back_to_the_candy_page_after_logging_in(client, brittle):
    candy_page = reverse("store:candy_detail", args=[brittle.pk])

    # I check that "next" is the candy's page and not /cart/add/, because
    # /cart/add/ only takes POST and coming back to it would give a 405.
    response = add(client, brittle, 1)
    assert response.url == f"{reverse('accounts:login')}?next={candy_page}"

    # Logging in from that link lands on the candy page, and nothing was added.
    response = client.post(
        response.url, {"username": "admin", "password": "cps5301", "next": candy_page}
    )
    assert response.status_code == 302
    assert response.url == candy_page
    assert client.get(response.url).status_code == 200
    assert CartItem.objects.count() == 0


@pytest.mark.parametrize("quantity", [0, -1, "abc"])
def test_a_bad_quantity_is_rejected_and_the_cart_does_not_change(
    logged_in, brittle, quantity
):
    response = add(logged_in, brittle, quantity)

    assert response.status_code == 302
    assert CartItem.objects.count() == 0


def test_more_than_the_stock_is_rejected_with_a_message(logged_in, brittle):
    response = add(logged_in, brittle, 41)
    assert CartItem.objects.count() == 0
    page = logged_in.get(response.url)
    assert "Only 40 Peanut Brittle in stock." in page.text
    assert "msg-cart-added" not in page.text


def test_the_stock_check_counts_what_is_already_in_the_cart(logged_in, brittle):
    add(logged_in, brittle, 30)
    add(logged_in, brittle, 20)

    assert CartItem.objects.get(candy=brittle).quantity == 30


def test_adding_needs_a_post(logged_in, brittle):
    response = logged_in.get(reverse("cart:add", args=[brittle.pk]))

    assert response.status_code == 405


def test_the_candy_page_has_an_add_to_cart_form(client, brittle):
    response = client.get(reverse("store:candy_detail", args=[brittle.pk]))

    assert "Add to cart" in response.text
    assert reverse("cart:add", args=[brittle.pk]) in response.text


def test_a_sold_out_candy_has_no_add_button(client):
    licorice = Candy.objects.get(name="Licorice Twists")

    response = client.get(reverse("store:candy_detail", args=[licorice.pk]))

    assert "Add to cart" not in response.text


def test_adding_from_the_page_shows_a_confirmation(logged_in, brittle):
    response = add(logged_in, brittle, 2)
    page = logged_in.get(response.url)

    assert "Added 2 x Peanut Brittle to your cart." in page.text
    assert "msg-cart-added" in page.text
    assert "cart-sugar-sprinkles" in page.text
