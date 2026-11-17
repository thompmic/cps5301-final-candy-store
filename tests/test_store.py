import pytest
from django.urls import reverse

from store.models import Candy

pytestmark = pytest.mark.django_db


def test_home_lists_every_candy_in_the_catalog(client):
    response = client.get(reverse("store:home"))

    assert response.status_code == 200
    for candy in Candy.objects.all():
        assert candy.name in response.text


def test_detail_page_shows_the_price(client):
    candy = Candy.objects.get(name="Peanut Brittle")

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    assert response.status_code == 200
    assert "$3.50" in response.text


def test_sold_out_candy_is_marked_out_of_stock(client):
    candy = Candy.objects.get(name="Licorice Twists")

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    assert "Out of stock" in response.text


def test_unknown_candy_returns_404(client):
    response = client.get(reverse("store:candy_detail", args=[9999]))

    assert response.status_code == 404
