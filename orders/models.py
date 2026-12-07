import uuid

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


def new_order_number():
    """Make an order number like KC-7F3A9C21."""
    # I took 8 characters from a random UUID so the number is short enough
    # to read to someone, and the unique=True on the field catches the rare
    # case where two orders ever land on the same one.
    return "KC-" + uuid.uuid4().hex[:8].upper()


class Order(models.Model):
    """One order a customer placed from their cart."""

    class Status(models.TextChoices):
        CREATED = "created", "Created"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"

    # I used PROTECT instead of CASCADE because an order is a store record.
    # Deleting a customer account shouldn't quietly wipe out their orders.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    number = models.CharField(
        max_length=11, unique=True, default=new_order_number, editable=False
    )
    # I set the default to Created so every new order starts there.
    # US-09 moves it on to Shipped and Delivered later.
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.CREATED
    )

    # I kept the shipping address on the order itself (not on the account),
    # so an old order still shows where it was sent even if the customer
    # moves. These are what the checkout form (US-07) fills in.
    shipping_name = models.CharField(max_length=100)
    shipping_address = models.CharField(max_length=200)
    shipping_city = models.CharField(max_length=100)
    # I added the state after seeing Michael S's checkout form (#28) asks for
    # it. It's the 2-letter code (NJ, NY...), which his form already checks.
    shipping_state = models.CharField(max_length=2)
    shipping_zip = models.CharField(max_length=10)

    # I store the total that was paid, so changing a candy's price later
    # doesn't change what an old order says it cost.
    total = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # I put the newest orders first, which is what order history (US-08) wants.
        # I added -id as a tiebreaker for two orders placed in the same instant.
        ordering = ["-created_at", "-id"]

    def save(self, *args, **kwargs):
        update_fields = kwargs.get("update_fields")
        status_will_be_saved = update_fields is None or "status" in update_fields

        with transaction.atomic():
            previous_status = None
            if not self._state.adding and status_will_be_saved:
                previous_status = (
                    type(self)
                    .objects.filter(pk=self.pk)
                    .values_list("status", flat=True)
                    .first()
                )

            is_new = self._state.adding
            super().save(*args, **kwargs)

            if is_new or (status_will_be_saved and previous_status != self.status):
                OrderStatusHistory.objects.create(order=self, status=self.status)

    def __str__(self):
        return f"Order {self.number}"

    def advance(self):
        """Move this order to its next status."""
        next_status = {
            self.Status.CREATED: self.Status.SHIPPED,
            self.Status.SHIPPED: self.Status.DELIVERED,
        }.get(self.status)
        if next_status is None:
            raise ValueError(f"Cannot advance an order with status {self.status!r}.")

        self.status = next_status
        self.save(update_fields=["status"])


class OrderStatusHistory(models.Model):
    """A timestamped record of an order status."""

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="status_history"
    )
    status = models.CharField(max_length=10, choices=Order.Status.choices)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.order.number}: {self.get_status_display()}"


class OrderItem(models.Model):
    """One candy in an order: how many were bought and what they cost."""

    # I added related_name="items" so I can write order.items.all(), the same
    # way the cart does. Deleting an order takes its items with it.
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    # I used PROTECT so a candy that someone already ordered can't be deleted
    # from the catalog and leave a hole in their order history.
    candy = models.ForeignKey("store.Candy", on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    # I save what was actually paid for this line (after the bundle deal),
    # not the candy's price, because the price can change after the order.
    price_paid = models.DecimalField(max_digits=8, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.candy}"
