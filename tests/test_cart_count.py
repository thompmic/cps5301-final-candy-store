import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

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


def add(client, name, quantity):
    candy = Candy.objects.get(name=name)
    return client.post(reverse("cart:add", args=[candy.pk]), {"quantity": quantity})


def count_on_home_page(client):
    # I read the number straight out of the template context, so these tests
    # check the context processor and not how the nav happens to look.
    return client.get(reverse("store:home")).context["cart_count"]


def test_visitor_has_a_count_of_zero(client):
    assert count_on_home_page(client) == 0


def test_empty_cart_has_a_count_of_zero(logged_in):
    assert count_on_home_page(logged_in) == 0


def test_count_adds_up_quantities_after_adding(logged_in):
    add(logged_in, "Peanut Brittle", 3)
    add(logged_in, "Peanut Brittle", 2)
    add(logged_in, "Gummy Bears", 4)

    # 3 + 2 of one candy and 4 of another = 9 items, not 2 lines.
    assert count_on_home_page(logged_in) == 9


def test_count_only_includes_my_own_cart(client, logged_in):
    add(logged_in, "Peanut Brittle", 3)

    other = get_user_model().objects.create_user(
        username="neo", password="candy-pass-123"
    )
    client.force_login(other)

    assert count_on_home_page(client) == 0
