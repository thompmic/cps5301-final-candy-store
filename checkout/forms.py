from django import forms
from django.core.validators import RegexValidator


class ShippingForm(forms.Form):
    """Where the order is shipped (US-07 T1)."""

    # I named the fields the same as the shipping fields on Order, so T3 can
    # hand cleaned_data straight to place_order without renaming anything.
    # The max lengths match Order too, so nothing gets cut off when it's saved.
    shipping_name = forms.CharField(label="Full name", max_length=100)
    shipping_address = forms.CharField(label="Street address", max_length=200)
    shipping_city = forms.CharField(label="City", max_length=100)
    # I took the 2-letter code (NJ, NY...) so every order spells the state
    # the same way.
    shipping_state = forms.CharField(
        label="State",
        validators=[
            RegexValidator(r"^[A-Za-z]{2}$", "Enter the 2-letter state code, e.g. NJ.")
        ],
    )
    # I didn't use max_length=5 here so a 6-digit ZIP gets the same message
    # as any other bad ZIP, instead of Django's generic "too long" one.
    shipping_zip = forms.CharField(
        label="ZIP code",
        validators=[RegexValidator(r"^\d{5}$", "Enter a 5-digit ZIP code.")],
    )

    def clean_shipping_state(self):
        # I store "nj" as "NJ" so the state looks the same on every order.
        return self.cleaned_data["shipping_state"].upper()
