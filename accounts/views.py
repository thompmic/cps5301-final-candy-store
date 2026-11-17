from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render

from .forms import RegistrationForm


def login_view(request):
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect("store:home")
    return render(request, "accounts/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("store:home")


def register(request):
    """Show the registration form.

    The form validates, and nothing is saved: creating the user account is
    one of the stories in the project backlog.
    """
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        messages.info(request, "Registration is not available yet.")
        return redirect("accounts:register")
    return render(request, "accounts/register.html", {"form": form})
