import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

from cart.models import Cart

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
