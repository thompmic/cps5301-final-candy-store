from django.contrib import admin

from .models import Candy


@admin.register(Candy)
class CandyAdmin(admin.ModelAdmin):
    list_display = ("name", "price", "stock", "bundle_eligible")
    list_editable = ("price", "stock", "bundle_eligible")
    search_fields = ("name",)
