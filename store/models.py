from django.db import models


class Candy(models.Model):
    """One product in the catalog."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=6, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    bundle_eligible = models.BooleanField(
        default=False,
        help_text="Every third unit of a bundle-eligible candy is free.",
    )

    class Meta:
        verbose_name_plural = "candies"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def in_stock(self):
        return self.stock > 0
