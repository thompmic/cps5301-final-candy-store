from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from orders.models import Order, OrderItem
from store.models import Candy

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
        shipping_state="NJ",
        shipping_zip="07083",
        total=Decimal("12.50"),
    )


def test_a_visitor_is_redirected_to_log_in(client):
    orders_url = reverse("orders:list")

    response = client.get(orders_url)

    assert response.status_code == 302
    assert response.url == f"{reverse('accounts:login')}?next={orders_url}"


def test_a_visitor_is_redirected_to_log_in_for_order_details(client, customer):
    order = make_order(customer)
    order_url = reverse("orders:detail", args=[order.number])

    response = client.get(order_url)

    assert response.status_code == 302
    assert response.url == f"{reverse('accounts:login')}?next={order_url}"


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


def test_order_numbers_link_to_order_details(client, customer):
    order = make_order(customer)
    client.force_login(customer)

    response = client.get(reverse("orders:list"))

    detail_url = reverse("orders:detail", args=[order.number])
    assert f'<a href="{detail_url}">{order.number}</a>' in response.text


def test_a_customer_can_view_their_order_details(client, customer):
    order = make_order(customer)
    candy = Candy.objects.create(
        name="Test Gummy Worms",
        description="Chewy.",
        price=Decimal("2.50"),
        stock=10,
    )
    OrderItem.objects.create(
        order=order, candy=candy, quantity=3, price_paid=Decimal("5.00")
    )
    client.force_login(customer)

    response = client.get(reverse("orders:detail", args=[order.number]))

    assert response.status_code == 200
    assert order.number in response.text
    assert "Keanu Reeves" in response.text
    assert "1000 Morris Ave" in response.text
    # I check the whole city line so a missing state fails the test (#38).
    assert "Union, NJ 07083" in response.text
    assert "3 x Test Gummy Worms" in response.text
    assert "$5.00" in response.text
    assert "$12.50" in response.text
    assert "Created" in response.text


def test_a_customer_can_view_their_order_status_history(client, customer):
    order = make_order(customer)
    order.status_history.create(status=Order.Status.SHIPPED)
    client.force_login(customer)

    response = client.get(reverse("orders:detail", args=[order.number]))

    assert response.status_code == 200
    assert "Status history" in response.text
    assert "Shipped" in response.text


def test_a_customer_cannot_view_another_customers_order(client, customer):
    other_customer = get_user_model().objects.create_user(
        username="neo", password="candy-pass-123"
    )
    other_order = make_order(other_customer)
    client.force_login(customer)

    response = client.get(reverse("orders:detail", args=[other_order.number]))

    assert response.status_code == 404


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
