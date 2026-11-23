import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

ADMIN = {"username": "admin", "password": "cps5301"}


def log_in(client, next_url=None):
    data = dict(ADMIN)
    if next_url is not None:
        data["next"] = next_url
    return client.post(reverse("accounts:login"), data)


def test_login_goes_back_to_next(client):
    candy_page = reverse("store:candy_detail", args=[1])

    response = log_in(client, candy_page)

    assert response.status_code == 302
    assert response.url == candy_page


def test_login_ignores_next_on_another_site(client):
    # I check this so our login page can't be used to bounce people to a
    # different website.
    response = log_in(client, "https://evil.example/steal")

    assert response.url == reverse("store:home")


def test_login_without_next_still_goes_to_the_catalog(client):
    response = log_in(client)

    assert response.url == reverse("store:home")


def test_login_page_keeps_next_in_a_hidden_field(client):
    candy_page = reverse("store:candy_detail", args=[1])

    response = client.get(reverse("accounts:login"), {"next": candy_page})

    assert f'name="next" value="{candy_page}"' in response.text
