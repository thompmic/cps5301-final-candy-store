from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password


class RegistrationForm(forms.Form):
    """The sign-up form with username and password validation."""

    username = forms.CharField(max_length=150)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean_username(self):
        username = self.cleaned_data["username"]
        if get_user_model().objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken.")
        return username

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirm_password = cleaned.get("confirm_password")
        if (
            password is not None
            and confirm_password is not None
            and password != confirm_password
        ):
            self.add_error("confirm_password", "The passwords do not match.")
        return cleaned
