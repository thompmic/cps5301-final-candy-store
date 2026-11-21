from django import forms


class AddToCartForm(forms.Form):
    """How many of one candy the customer wants to add to their cart."""

    # I set min_value=1 so 0 and negative numbers are rejected by the form.
    quantity = forms.IntegerField(min_value=1, initial=1)

    # I pass in the candy and how many are already in the cart, because the
    # stock check has to count both: 30 in the cart + 20 more can't pass 40.
    def __init__(self, *args, candy, already_in_cart=0, **kwargs):
        super().__init__(*args, **kwargs)
        self.candy = candy
        self.already_in_cart = already_in_cart

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        if self.already_in_cart + quantity > self.candy.stock:
            raise forms.ValidationError(
                f"Only {self.candy.stock} {self.candy.name} in stock."
            )
        return quantity
