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


@pytest.mark.parametrize(
    ("candy_name", "has_badge"),
    [
        ("Gummy Bears", True),
        ("Peanut Brittle", False),
    ],
)
def test_bundle_badge_is_only_on_bundle_eligible_candies(client, candy_name, has_badge):
    candy = Candy.objects.get(name=candy_name)

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    assert ("Bundle deal" in response.text) is has_badge


def test_catalog_badges_only_bundle_eligible_candies(client):
    response = client.get(reverse("store:home"))

    eligible_count = Candy.objects.filter(bundle_eligible=True).count()
    assert response.text.count("Bundle deal") == eligible_count


def test_unknown_candy_returns_404(client):
    response = client.get(reverse("store:candy_detail", args=[9999]))

    assert response.status_code == 404
