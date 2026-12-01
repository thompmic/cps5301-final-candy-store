from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class InventoryNavLinkTests(TestCase):
    def setUp(self):
        User = get_user_model()
        User.objects.create_user(username="staff", password="pass12345", is_staff=True)
        User.objects.create_user(username="customer", password="pass12345")
        self.link = f'href="{reverse("store:inventory")}"'

    def test_staff_sees_inventory_link(self):
        self.client.login(username="staff", password="pass12345")
        resp = self.client.get(reverse("store:home"))
        self.assertContains(resp, self.link)

    def test_customer_does_not_see_inventory_link(self):
        self.client.login(username="customer", password="pass12345")
        resp = self.client.get(reverse("store:home"))
        self.assertNotContains(resp, self.link)

    def test_visitor_does_not_see_inventory_link(self):
        resp = self.client.get(reverse("store:home"))
        self.assertNotContains(resp, self.link)
