import pytest
from django.urls import reverse

from store.models import Candy


@pytest.fixture
def candy():
    return Candy.objects.create(
        name="Test Inventory Candy", description="Chewy", price="2.50", stock=7
    )


@pytest.mark.django_db
def test_inventory_redirects_anonymous_user_to_login(client):
    response = client.get(reverse("store:inventory"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_inventory_forbids_customers(client, django_user_model):
    user = django_user_model.objects.create_user(
        username="customer", password="pw12345!"
    )
    client.force_login(user)
    response = client.get(reverse("store:inventory"))
    assert response.status_code == 403


@pytest.mark.django_db
def test_inventory_lists_candies_for_staff(client, django_user_model, candy):
    staff = django_user_model.objects.create_user(
        username="staff", password="pw12345!", is_staff=True
    )
    client.force_login(staff)
    response = client.get(reverse("store:inventory"))
    assert response.status_code == 200
    assert candy in response.context["candies"]
    assert "Test Inventory Candy" in response.content.decode()
