import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from store.models import Candy

pytestmark = pytest.mark.django_db


@pytest.fixture
def customer():
    return get_user_model().objects.create_user(
        username="keanu", password="candy-pass-123"
    )


@pytest.fixture
def logged_in(client, customer):
    client.force_login(customer)
    return client


def add(client, name, quantity):
    candy = Candy.objects.get(name=name)
    client.post(reverse("cart:add", args=[candy.pk]), {"quantity": quantity})


def cart_page(client):
    return client.get(reverse("cart:detail"))


def test_a_visitor_is_sent_to_log_in_and_comes_back_to_the_cart(client):
    response = cart_page(client)

    assert response.status_code == 302
    assert response.url == f"{reverse('accounts:login')}?next={reverse('cart:detail')}"


def test_an_empty_cart_says_so_and_links_to_the_candies(logged_in):
    response = cart_page(logged_in)

    assert response.status_code == 200
    assert "Your cart is empty" in response.text
    assert f'href="{reverse("store:home")}"' in response.text


def test_a_line_shows_unit_price_quantity_and_line_total(logged_in):
    # Peanut Brittle is $3.50 and has no bundle deal: 2 x $3.50 = $7.00.
    add(logged_in, "Peanut Brittle", 2)

    response = cart_page(logged_in)

    line = response.context["lines"][0]
    assert line["candy"].name == "Peanut Brittle"
    assert str(line["unit_price"]) == "3.50"
    assert line["quantity"] == 2
    assert str(line["line_total"]) == "7.00"
    assert not line["saving"]
    assert "$7.00" in response.text


def test_the_bundle_deal_makes_every_third_unit_free_and_shows_the_saving(logged_in):
    # The example from the story: 3 Gummy Bears at $2.25 cost $4.50.
    add(logged_in, "Gummy Bears", 3)

    response = cart_page(logged_in)

    line = response.context["lines"][0]
    assert str(line["line_total"]) == "4.50"
    assert str(line["saving"]) == "2.25"
    assert "-$2.25" in response.text


def test_the_cart_total_adds_up_every_line(logged_in):
    add(logged_in, "Peanut Brittle", 2)  # $7.00
    add(logged_in, "Gummy Bears", 3)  # $4.50 after the deal

    response = cart_page(logged_in)

    assert str(response.context["cart_total"]) == "11.50"
    assert str(response.context["total_saving"]) == "2.25"
    assert "$11.50" in response.text


def test_i_only_see_my_own_cart(client, logged_in):
    add(logged_in, "Peanut Brittle", 2)

    other = get_user_model().objects.create_user(
        username="neo", password="candy-pass-123"
    )
    client.force_login(other)

    assert "Your cart is empty" in cart_page(client).text


def test_each_line_has_a_quantity_form_that_posts_to_update(logged_in):
    add(logged_in, "Peanut Brittle", 2)

    response = cart_page(logged_in)

    item_id = response.context["lines"][0]["item_id"]
    assert f'action="{reverse("cart:update", args=[item_id])}"' in response.text
    # The box starts at the current quantity and can't go past the stock (40).
    assert 'name="quantity" value="2" min="1" max="40"' in response.text


def test_each_line_has_a_remove_form(logged_in):
    add(logged_in, "Peanut Brittle", 2)

    response = cart_page(logged_in)

    item_id = response.context["lines"][0]["item_id"]
    assert f'action="{reverse("cart:remove", args=[item_id])}"' in response.text
    assert ">Remove</button>" in response.text


def test_changing_the_quantity_on_the_page_updates_the_total(logged_in):
    add(logged_in, "Peanut Brittle", 2)
    item_id = cart_page(logged_in).context["lines"][0]["item_id"]

    response = logged_in.post(
        reverse("cart:update", args=[item_id]), {"quantity": 4}, follow=True
    )

    # 4 x $3.50 = $14.00, and the cart page is shown again.
    assert str(response.context["cart_total"]) == "14.00"
    assert "$14.00" in response.text


def test_removing_the_last_line_leaves_an_empty_cart(logged_in):
    add(logged_in, "Peanut Brittle", 2)
    item_id = cart_page(logged_in).context["lines"][0]["item_id"]

    response = logged_in.post(reverse("cart:remove", args=[item_id]), follow=True)

    assert "Your cart is empty" in response.text
