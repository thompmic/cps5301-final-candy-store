from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from orders.models import Order

pytestmark = pytest.mark.django_db


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(
        username="keanu", password="candy-pass-123"
    )


def make_order(user):
    return Order.objects.create(
        user=user,
        shipping_name="Keanu Reeves",
        shipping_address="1000 Morris Ave",
        shipping_city="Union",
        shipping_zip="07083",
        total=Decimal("12.50"),
    )


def test_a_visitor_is_redirected_to_log_in(client):
    orders_url = reverse("orders:list")

    response = client.get(orders_url)

    assert response.status_code == 302
    assert response.url == f"{reverse('accounts:login')}?next={orders_url}"


def test_a_customer_only_sees_their_own_orders(client, customer):
    own_order = make_order(customer)
    other_customer = get_user_model().objects.create_user(
        username="neo", password="candy-pass-123"
    )
    make_order(other_customer)
    client.force_login(customer)

    response = client.get(reverse("orders:list"))

    assert response.status_code == 200
    assert list(response.context["orders"]) == [own_order]


def test_a_customer_sees_their_orders_newest_first(client, customer):
    older_order = make_order(customer)
    newer_order = make_order(customer)
    Order.objects.filter(pk=older_order.pk).update(
        created_at=timezone.now() - timedelta(days=1)
    )
    client.force_login(customer)

    response = client.get(reverse("orders:list"))

    assert list(response.context["orders"]) == [newer_order, older_order]


def test_a_customer_with_no_orders_sees_an_empty_message(client, customer):
    client.force_login(customer)

    response = client.get(reverse("orders:list"))

    assert response.status_code == 200
    assert "You have no orders yet." in response.text
    assert not response.context["orders"]
