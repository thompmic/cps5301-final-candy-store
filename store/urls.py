from django.urls import path

from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),
    path("candy/<int:pk>/", views.candy_detail, name="candy_detail"),
    path("inventory/", views.inventory, name="inventory"),
]
