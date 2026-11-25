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


def update(client, item, quantity):
    return client.post(reverse("cart:update", args=[item.pk]), {"quantity": quantity})


def quantity_of(item):
    item.refresh_from_db()
    return item.quantity


def test_updating_sets_the_new_quantity(logged_in, item):
    response = update(logged_in, item, 7)

    assert response.status_code == 302
    assert response.url == reverse("cart:detail")
    # 7 replaces the 3 that was there, it isn't added on top.
    assert quantity_of(item) == 7


def test_updating_can_lower_the_quantity(logged_in, item):
    update(logged_in, item, 1)

    assert quantity_of(item) == 1


def test_updating_shows_a_message(logged_in, item):
    response = logged_in.post(
        reverse("cart:update", args=[item.pk]), {"quantity": 5}, follow=True
    )

    assert "Updated Peanut Brittle to 5 in your cart." in response.content.decode()


def test_updating_up_to_the_whole_stock_is_allowed(logged_in, item):
    # The 3 already in the cart don't count here, because 40 is the new total.
    update(logged_in, item, 40)

    assert quantity_of(item) == 40


def test_updating_to_more_than_the_stock_is_rejected(logged_in, item):
    response = logged_in.post(
        reverse("cart:update", args=[item.pk]), {"quantity": 41}, follow=True
    )

    assert "Only 40 Peanut Brittle in stock." in response.content.decode()
    assert quantity_of(item) == 3


@pytest.mark.parametrize("bad", [0, -2, "abc", ""])
def test_a_bad_quantity_is_rejected_and_the_line_does_not_change(logged_in, item, bad):
    update(logged_in, item, bad)

    assert quantity_of(item) == 3


def test_updating_someone_elses_line_is_a_404(logged_in, someone_elses_item):
    response = update(logged_in, someone_elses_item, 5)

    assert response.status_code == 404
    assert quantity_of(someone_elses_item) == 2


def test_a_visitor_is_sent_to_log_in_and_nothing_is_updated(client, item):
    response = update(client, item, 5)

    assert response.status_code == 302
    assert reverse("accounts:login") in response.url
    assert quantity_of(item) == 3


def test_updating_needs_a_post(logged_in, item):
    response = logged_in.get(reverse("cart:update", args=[item.pk]))

    assert response.status_code == 405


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
