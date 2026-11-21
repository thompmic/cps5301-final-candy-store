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


class CartItem(models.Model):
    """One candy in a cart, and how many of it the customer wants."""

    # I added related_name="items" so I can write cart.items.all() later.
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    # I used PROTECT here because a candy that is sitting in someone's cart
    # shouldn't be deletable from the catalog by accident.
    candy = models.ForeignKey("store.Candy", on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        # I added this so the same candy can't show up twice in one cart.
        # Adding it again should bump the quantity instead of making a new row.
        constraints = [
            models.UniqueConstraint(
                fields=["cart", "candy"], name="one_row_per_candy_per_cart"
            ),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.candy}"
