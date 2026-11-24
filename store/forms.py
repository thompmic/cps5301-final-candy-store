from decimal import Decimal

from django import forms

from .models import Candy


class CandyForm(forms.ModelForm):
    class Meta:
        model = Candy
        fields = ["name", "description", "price", "stock", "bundle_eligible"]

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        others = Candy.objects.filter(name__iexact=name)
        if self.instance.pk:  # editing: don't compare the candy with itself
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError("A candy with this name already exists.")
        return name

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price <= Decimal("0"):
            raise forms.ValidationError("Price must be greater than 0.")
        return price
