import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from cart.models import Cart, CartItem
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
def item(customer):
    # Peanut Brittle has 40 in stock in the seeded catalog.
    brittle = Candy.objects.get(name="Peanut Brittle")
    cart = Cart.objects.create(user=customer)
    return CartItem.objects.create(cart=cart, candy=brittle, quantity=3)


@pytest.fixture
def someone_elses_item():
    # I give another customer their own cart line, to check nobody else can
    # touch it.
    other = get_user_model().objects.create_user(
        username="neo", password="candy-pass-456"
    )
    gummies = Candy.objects.get(name="Gummy Bears")
    cart = Cart.objects.create(user=other)
    return CartItem.objects.create(cart=cart, candy=gummies, quantity=2)


def remove(client, item):
    return client.post(reverse("cart:remove", args=[item.pk]))


def test_removing_a_line_deletes_it_and_goes_back_to_the_cart(logged_in, item):
    response = remove(logged_in, item)

    assert response.status_code == 302
    assert response.url == reverse("cart:detail")
    assert not CartItem.objects.filter(pk=item.pk).exists()


def test_removing_shows_a_message(logged_in, item):
    response = logged_in.post(reverse("cart:remove", args=[item.pk]), follow=True)

    assert "Removed Peanut Brittle from your cart." in response.content.decode()


def test_removing_someone_elses_line_is_a_404(logged_in, someone_elses_item):
    response = remove(logged_in, someone_elses_item)

    assert response.status_code == 404
    assert CartItem.objects.filter(pk=someone_elses_item.pk).exists()


def test_a_visitor_is_sent_to_log_in_and_nothing_is_removed(client, item):
    response = remove(client, item)

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url
    assert CartItem.objects.filter(pk=item.pk).exists()


def test_removing_needs_a_post(logged_in, item):
    response = logged_in.get(reverse("cart:remove", args=[item.pk]))

    assert response.status_code == 405
    assert CartItem.objects.filter(pk=item.pk).exists()
