from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from store.models import Candy


class EditCandyTests(TestCase):
    def setUp(self):
        User = get_user_model()
        User.objects.create_user(username="staff", password="pass12345", is_staff=True)
        User.objects.create_user(username="customer", password="pass12345")
        self.candy = Candy.objects.create(
            name="Test Taffy",
            description="Chewy.",
            price=Decimal("1.25"),
            stock=10,
        )
        self.url = reverse("store:candy_edit", args=[self.candy.pk])
        self.changes = {
            "name": "Test Taffy Deluxe",
            "description": "Extra chewy.",
            "price": "1.75",
            "stock": "8",
        }

    def login_staff(self):
        self.client.login(username="staff", password="pass12345")

    def assert_unchanged(self):
        self.candy.refresh_from_db()
        self.assertEqual(self.candy.name, "Test Taffy")
        self.assertEqual(self.candy.price, Decimal("1.25"))

    # --- access ---
    def test_anonymous_user_redirected_to_login(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_non_staff_get_forbidden(self):
        self.client.login(username="customer", password="pass12345")
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_non_staff_post_is_refused(self):
        self.client.login(username="customer", password="pass12345")
        resp = self.client.post(self.url, self.changes)
        self.assertEqual(resp.status_code, 403)
        self.assert_unchanged()

    def test_missing_candy_gives_404(self):
        self.login_staff()
        resp = self.client.get(reverse("store:candy_edit", args=[999999]))
        self.assertEqual(resp.status_code, 404)

    def test_staff_sees_form_filled_in(self):
        self.login_staff()
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'value="Test Taffy"')
        self.assertContains(resp, "Save changes")

    # --- happy path ---
    def test_change_shows_in_catalog(self):
        self.login_staff()
        resp = self.client.post(self.url, self.changes)
        detail = reverse("store:candy_detail", args=[self.candy.pk])
        self.assertRedirects(resp, detail)

        self.candy.refresh_from_db()
        self.assertEqual(self.candy.name, "Test Taffy Deluxe")
        self.assertEqual(self.candy.price, Decimal("1.75"))
        self.assertEqual(self.candy.stock, 8)

        catalog = self.client.get(reverse("store:home"))
        self.assertContains(catalog, "Test Taffy Deluxe")

    def test_staff_see_a_message_after_saving(self):
        # I check the candy page shows a message so staff know the edit saved (#38).
        self.login_staff()
        resp = self.client.post(self.url, self.changes, follow=True)
        self.assertContains(resp, "Saved changes to Test Taffy Deluxe.")

    def test_can_save_without_changing_the_name(self):
        self.login_staff()
        data = {**self.changes, "name": "Test Taffy"}
        resp = self.client.post(self.url, data)
        self.assertEqual(resp.status_code, 302)
        self.candy.refresh_from_db()
        self.assertEqual(self.candy.price, Decimal("1.75"))

    # --- invalid input is rejected ---
    def _assert_rejected(self, field, value):
        self.login_staff()
        resp = self.client.post(self.url, {**self.changes, field: value})
        self.assertEqual(resp.status_code, 200)
        self.assertIn(field, resp.context["form"].errors)
        self.assert_unchanged()

    def test_zero_price_rejected(self):
        self._assert_rejected("price", "0")

    def test_negative_stock_rejected(self):
        self._assert_rejected("stock", "-1")

    def test_blank_name_rejected(self):
        self._assert_rejected("name", "   ")

    def test_another_candys_name_rejected(self):
        Candy.objects.create(
            name="Other Toffee", description="x", price=Decimal("1.00"), stock=1
        )
        self._assert_rejected("name", "other toffee")

    # --- Edit link ---
    def test_staff_sees_edit_link_on_candy_page(self):
        self.login_staff()
        page = self.client.get(reverse("store:candy_detail", args=[self.candy.pk]))
        self.assertContains(page, f'href="{self.url}"')

    def test_customer_does_not_see_edit_link(self):
        self.client.login(username="customer", password="pass12345")
        page = self.client.get(reverse("store:candy_detail", args=[self.candy.pk]))
        self.assertNotContains(page, f'href="{self.url}"')
