import pytest
from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.urls import reverse

from store.models import Candy

pytestmark = pytest.mark.django_db


def test_home_lists_every_candy_in_the_catalog(client):
    response = client.get(reverse("store:home"))

    assert response.status_code == 200
    for candy in Candy.objects.all():
        assert candy.name in response.text


def test_catalog_cards_show_accessible_illustrations_for_every_candy(client):
    response = client.get(reverse("store:home"))

    images = [
        line for line in response.text.splitlines() if 'class="candy-art"' in line
    ]
    assert len(images) == response.context["candies"].count()

    for candy in response.context["candies"]:
        assert f'alt="Illustration of {candy.name}"' in response.text

    for line in images:
        source = line.split('src="', 1)[1].split('"', 1)[0]
        image_path = source.removeprefix(static("images/candies/"))
        image_path = f"images/candies/{image_path}"
        assert finders.find(image_path)


def test_new_candy_uses_the_generic_catalog_illustration(client):
    Candy.objects.create(
        name="New Seasonal Candy",
        description="A seasonal treat.",
        price="1.25",
        stock=5,
    )

    response = client.get(reverse("store:home"))

    expected_source = static("images/candies/generic.svg")
    assert (
        f'src="{expected_source}" alt="Illustration of New Seasonal Candy"'
        in response.text
    )


def test_detail_page_shows_the_price(client):
    candy = Candy.objects.get(name="Peanut Brittle")

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    assert response.status_code == 200
    assert "$3.50" in response.text


@pytest.mark.parametrize(
    ("candy_name", "accent_color"),
    [
        ("Chocolate Bar", "#7a4937"),
        ("Peanut Brittle", "#c38a35"),
        ("Rock Candy", "#49a6c2"),
    ],
)
def test_detail_card_uses_the_candy_accent_color(client, candy_name, accent_color):
    candy = Candy.objects.get(name=candy_name)

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    assert f'style="--candy-accent: {accent_color};"' in response.text


@pytest.mark.parametrize(
    ("candy_name", "illustration"),
    [
        ("Licorice Twists", "licorice-twists.png"),
        ("Peanut Brittle", "peanut-brittle.svg"),
        ("Rock Candy", "rock-candy.svg"),
        ("Sour Belts", "sour-belts.svg"),
    ],
)
def test_detail_page_shows_the_matching_candy_illustration(
    client, candy_name, illustration
):
    candy = Candy.objects.get(name=candy_name)

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    expected_source = static(f"images/candies/{illustration}")
    assert (
        f'src="{expected_source}" alt="Illustration of {candy.name}"' in response.text
    )


def test_sold_out_candy_is_marked_out_of_stock(client):
    candy = Candy.objects.get(name="Licorice Twists")

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    assert "Out of stock" in response.text


@pytest.mark.parametrize(
    ("candy_name", "has_deal"),
    [
        ("Gummy Bears", True),
        ("Peanut Brittle", False),
    ],
)
def test_bundle_deal_text_is_only_on_bundle_eligible_candies(
    client, candy_name, has_deal
):
    candy = Candy.objects.get(name=candy_name)

    response = client.get(reverse("store:candy_detail", args=[candy.pk]))

    deal_text = "Bundle deal: every third one is free."
    assert (deal_text in response.text) is has_deal


def test_catalog_badges_only_bundle_eligible_candies(client):
    response = client.get(reverse("store:home"))

    eligible_count = Candy.objects.filter(bundle_eligible=True).count()
    assert response.text.count("Bundle deal") == eligible_count


def test_unknown_candy_returns_404(client):
    response = client.get(reverse("store:candy_detail", args=[9999]))

    assert response.status_code == 404
