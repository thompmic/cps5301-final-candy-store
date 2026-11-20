from django.conf import settings
from django.db import models


class Cart(models.Model):
    """The shopping cart that belongs to one signed-in customer."""

    # I made this a OneToOneField so every customer gets exactly one cart.
    # If the account gets deleted, their cart goes with it.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cart",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart for {self.user}"
