import pytest
from django.contrib.auth.models import User
from django.test import override_settings
from django.urls import reverse

pytestmark = pytest.mark.django_db


def home_html(client):
    response = client.get(reverse("store:home"))
    assert response.status_code == 200
    return response.content.decode()


def test_visitor_nav_shows_log_in_and_register(client):
    html = home_html(client)
    assert "Log in" in html
    assert "Register" in html
    assert "Orders" not in html
    assert "Log out" not in html
    assert "Admin" not in html


def test_customer_nav_shows_name_and_log_out(client):
    user = User.objects.create_user("sam", password="candy-pass-2026")
    client.force_login(user)
    html = home_html(client)
    assert "Hi, sam" in html
    assert "Log out" in html
    assert f'href="{reverse("orders:list")}"' in html
    assert "Log in" not in html
    assert "Admin" not in html


def test_staff_nav_also_shows_admin(client):
    user = User.objects.create_user("boss", password="candy-pass-2026", is_staff=True)
    client.force_login(user)
    html = home_html(client)
    assert "Admin" in html
    assert "Log out" in html


def test_every_page_uses_the_layout(client):
    html = home_html(client)
    assert "site-header" in html
    assert "site-footer" in html
    assert "<main" in html


def test_custom_404_page_uses_the_shared_layout(client):
    with override_settings(DEBUG=False):
        response = client.get("/this-page-does-not-exist/")

    assert response.status_code == 404
    html = response.content.decode()
    assert "Page not found" in html
    assert "site-header" in html
    assert "Back to the candy store" in html
