from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from store.models import Candy


class AddCandyTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(
            username="staff", password="pass12345", is_staff=True
        )
        self.customer = User.objects.create_user(
            username="customer", password="pass12345"
        )
        self.url = reverse("store:candy_add")
        self.valid = {
            "name": "Sour Worms",
            "description": "Tangy gummy worms.",
            "price": "2.50",
            "stock": "40",
        }

    # --- access ---
    def test_anonymous_user_redirected_to_login(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 302)

    def test_non_staff_user_forbidden(self):
        self.client.login(username="customer", password="pass12345")
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 403)

    def test_staff_sees_form(self):
        self.client.login(username="staff", password="pass12345")
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "<form")

    # --- happy path ---
    def test_new_candy_appears_in_catalog(self):
        self.client.login(username="staff", password="pass12345")
        resp = self.client.post(self.url, self.valid)
        self.assertRedirects(resp, reverse("store:home"))

        candy = Candy.objects.get(name="Sour Worms")
        self.assertEqual(candy.price, Decimal("2.50"))
        self.assertEqual(candy.stock, 40)

        catalog = self.client.get(reverse("store:home"))
        self.assertContains(catalog, "Sour Worms")

    def test_staff_see_a_message_after_adding(self):
        # I check the page staff land on so they know the candy was saved (#38).
        self.client.login(username="staff", password="pass12345")
        resp = self.client.post(self.url, self.valid, follow=True)
        self.assertContains(resp, "Added Sour Worms.")

    # --- invalid input is rejected ---
    def _assert_rejected(self, field, value):
        self.client.login(username="staff", password="pass12345")
        resp = self.client.post(self.url, {**self.valid, field: value})
        self.assertEqual(resp.status_code, 200)  # form re-rendered
        self.assertIn(field, resp.context["form"].errors)
        self.assertFalse(
            Candy.objects.filter(description=self.valid["description"]).exists()
        )

    def test_zero_price_rejected(self):
        self._assert_rejected("price", "0")

    def test_negative_price_rejected(self):
        self._assert_rejected("price", "-1.00")

    def test_non_numeric_price_rejected(self):
        self._assert_rejected("price", "abc")

    def test_negative_stock_rejected(self):
        self._assert_rejected("stock", "-5")

    def test_non_numeric_stock_rejected(self):
        self._assert_rejected("stock", "lots")

    def test_blank_name_rejected(self):
        self._assert_rejected("name", "   ")

    def test_duplicate_name_rejected_case_insensitive(self):
        Candy.objects.create(
            name="Sour Worms", description="Existing", price=Decimal("1.00"), stock=1
        )
        self.client.login(username="staff", password="pass12345")
        resp = self.client.post(self.url, {**self.valid, "name": "sour worms"})
        self.assertIn("name", resp.context["form"].errors)
        self.assertEqual(Candy.objects.filter(name__iexact="sour worms").count(), 1)

    # --- nav link ---
    def test_staff_sees_add_candy_link_in_nav(self):
        self.client.login(username="staff", password="pass12345")
        resp = self.client.get(reverse("store:home"))
        self.assertContains(resp, f'href="{self.url}"')

    def test_customer_does_not_see_add_candy_link(self):
        self.client.login(username="customer", password="pass12345")
        resp = self.client.get(reverse("store:home"))
        self.assertNotContains(resp, f'href="{self.url}"')

    def test_visitor_does_not_see_add_candy_link(self):
        resp = self.client.get(reverse("store:home"))
        self.assertNotContains(resp, f'href="{self.url}"')
