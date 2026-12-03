from django import forms
from django.core.validators import RegexValidator

from .payments import CardPayment, GiftCardPayment, PaymentMethod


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


class PaymentForm(forms.Form):
    """How the customer pays (US-07 T3)."""

    CARD = "card"
    GIFT_CARD = "gift_card"

    # I kept this as its own form instead of adding fields to ShippingForm,
    # so the shipping form from T1 (and its tests) stays exactly the same.
    payment_method = forms.ChoiceField(
        label="Pay with",
        choices=[(CARD, "Card"), (GIFT_CARD, "Gift card")],
        widget=forms.RadioSelect,
    )
    # Both are optional here; clean() requires the one that was picked.
    card_number = forms.CharField(label="Card number", required=False, max_length=23)
    gift_card_code = forms.CharField(
        label="Gift card code", required=False, max_length=20
    )

    def clean(self):
        cleaned = super().clean()
        method = cleaned.get("payment_method")
        if method == self.CARD and not cleaned.get("card_number"):
            self.add_error("card_number", "Enter your card number.")
        if method == self.GIFT_CARD and not cleaned.get("gift_card_code"):
            self.add_error("gift_card_code", "Enter your gift card code.")
        return cleaned

    def strategy(self) -> PaymentMethod:
        """The payment strategy (from T2) for what the customer picked."""
        # This is the only place that knows which class goes with which
        # choice, so the view just calls strategy().pay(total).
        if self.cleaned_data["payment_method"] == self.CARD:
            return CardPayment(self.cleaned_data["card_number"])
        return GiftCardPayment(self.cleaned_data["gift_card_code"])
