"""Create the store owner's account: username admin, password cps5301."""

from django.contrib.auth.hashers import make_password
from django.db import migrations


def add_admin(apps, schema_editor):
    User = apps.get_model("auth", "User")
    User.objects.get_or_create(
        username="admin",
        defaults={
            "password": make_password("cps5301"),
            "email": "admin@example.com",
            "is_staff": True,
            "is_superuser": True,
        },
    )


def remove_admin(apps, schema_editor):
    User = apps.get_model("auth", "User")
    User.objects.filter(username="admin").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(add_admin, remove_admin),
    ]
