import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.db.models import ProtectedError

from cart.models import Cart, CartItem
from store.models import Candy

pytestmark = pytest.mark.django_db


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(
        username="keanu", password="candy-pass-123"
    )


def test_a_customer_can_have_a_cart(customer):
    cart = Cart.objects.create(user=customer)

    assert customer.cart == cart
    assert str(cart) == "Cart for keanu"


def test_a_customer_cannot_have_two_carts(customer):
    Cart.objects.create(user=customer)

    with pytest.raises(IntegrityError):
        Cart.objects.create(user=customer)


def test_deleting_the_customer_deletes_their_cart(customer):
    Cart.objects.create(user=customer)

    customer.delete()

    assert Cart.objects.count() == 0


@pytest.fixture
def cart(customer):
    return Cart.objects.create(user=customer)


@pytest.fixture
def brittle():
    return Candy.objects.get(name="Peanut Brittle")


def test_a_cart_can_hold_a_candy_with_a_quantity(cart, brittle):
    item = CartItem.objects.create(cart=cart, candy=brittle, quantity=3)

    assert list(cart.items.all()) == [item]
    assert str(item) == "3 x Peanut Brittle"


def test_quantity_defaults_to_one(cart, brittle):
    item = CartItem.objects.create(cart=cart, candy=brittle)

    assert item.quantity == 1


def test_the_same_candy_cannot_be_in_one_cart_twice(cart, brittle):
    CartItem.objects.create(cart=cart, candy=brittle)

    with pytest.raises(IntegrityError):
        CartItem.objects.create(cart=cart, candy=brittle)


def test_deleting_the_cart_deletes_its_items(cart, brittle):
    CartItem.objects.create(cart=cart, candy=brittle)

    cart.delete()

    assert CartItem.objects.count() == 0


def test_a_candy_in_a_cart_cannot_be_deleted(cart, brittle):
    CartItem.objects.create(cart=cart, candy=brittle)

    with pytest.raises(ProtectedError):
        brittle.delete()
