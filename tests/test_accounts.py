import pytest
from django.contrib.auth.models import User
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_admin_can_log_in(client):
    response = client.post(
        reverse("accounts:login"), {"username": "admin", "password": "cps5301"}
    )

    assert response.status_code == 302
    assert response.url == reverse("store:home")


def test_wrong_password_is_rejected(client):
    response = client.post(
        reverse("accounts:login"), {"username": "admin", "password": "wrong"}
    )

    assert response.status_code == 200
    assert "Please enter a correct username and password" in response.text


def test_registration_page_renders_the_form(client):
    response = client.get(reverse("accounts:register"))

    assert response.status_code == 200
    assert 'name="confirm_password"' in response.text


def test_registration_rejects_mismatched_passwords(client):
    response = client.post(
        reverse("accounts:register"),
        {
            "username": "sam",
            "email": "sam@example.com",
            "password": "candy-counter-2026",
            "confirm_password": "something-else",
        },
    )

    assert response.status_code == 200
    assert "The passwords do not match." in response.text
    assert not User.objects.filter(username="sam").exists()


def test_registration_creates_user_with_hashed_password(client):
    response = client.post(
        reverse("accounts:register"),
        {
            "username": "casey",
            "email": "casey@example.com",
            "password": "candy-counter-2026",
            "confirm_password": "candy-counter-2026",
        },
        follow=True,
    )

    user = User.objects.get(username="casey")

    assert response.redirect_chain == [(reverse("store:home"), 302)]
    assert client.session.get("_auth_user_id") == str(user.pk)
    assert "Welcome, casey!" in response.text
    assert user.email == "casey@example.com"
    assert user.password != "candy-counter-2026"
    assert user.check_password("candy-counter-2026")

    logout_response = client.post(reverse("accounts:logout"), follow=True)

    assert logout_response.redirect_chain == [(reverse("store:home"), 302)]
    assert "_auth_user_id" not in client.session

    login_response = client.post(
        reverse("accounts:login"),
        {"username": "casey", "password": "candy-counter-2026"},
        follow=True,
    )

    assert login_response.redirect_chain == [(reverse("store:home"), 302)]
    assert client.session.get("_auth_user_id") == str(user.pk)
