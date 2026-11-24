from django.urls import path

from . import views

app_name = "store"

urlpatterns = [
    path("", views.home, name="home"),
    path("candy/<int:pk>/", views.candy_detail, name="candy_detail"),
    path("candy/add/", views.candy_add, name="candy_add"),
    path("candy/<int:pk>/edit/", views.candy_edit, name="candy_edit"),
    path("inventory/", views.inventory, name="inventory"),
]
