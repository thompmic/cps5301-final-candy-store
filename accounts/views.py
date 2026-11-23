from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import RegistrationForm


def _safe_next(request):
    """Return the page to go back to after logging in, or None."""
    # I only follow "next" when it points at our own site. Otherwise anyone
    # could send a link like ?next=https://evil.example and log people in
    # straight onto their page (an open redirect).
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return None


def login_view(request):
    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        # I send people back to the page they came from (like the candy they
        # wanted to add to their cart), and to the catalog if there isn't one.
        return redirect(_safe_next(request) or "store:home")
    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": _safe_next(request) or ""},
    )


def logout_view(request):
    logout(request)
    return redirect("store:home")


def register(request):
    """Register a user from valid form data."""
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = get_user_model().objects.create_user(
            username=form.cleaned_data["username"],
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
        )
        login(request, user)
        messages.success(request, f"Welcome, {user.username}!")
        return redirect("store:home")
    return render(request, "accounts/register.html", {"form": form})
