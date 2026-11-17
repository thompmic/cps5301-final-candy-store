"""Fill the catalog with the candies sold at the Kean campus counter."""

from django.db import migrations

CANDIES = [
    ("Chocolate Bar", "Milk chocolate, 45 g bar.", "1.75", 120, False),
    ("Gummy Bears", "Fruit gummies, 100 g bag.", "2.25", 80, True),
    ("Peanut Brittle", "Crunchy brittle with roasted peanuts, 100 g.", "3.50", 40, False),
    ("Rock Candy", "Crystal sugar on a stick, assorted flavors.", "1.50", 60, True),
    ("Sour Belts", "Sour rainbow belts, 90 g bag.", "2.00", 75, True),
    ("Caramel Chews", "Soft caramels, 150 g bag.", "2.75", 50, False),
    ("Lollipops", "Swirl lollipop, one piece.", "0.75", 200, True),
    ("Licorice Twists", "Red licorice twists, 120 g bag.", "2.50", 0, False),
]


def add_candies(apps, schema_editor):
    Candy = apps.get_model("store", "Candy")
    for name, description, price, stock, bundle_eligible in CANDIES:
        Candy.objects.get_or_create(
            name=name,
            defaults={
                "description": description,
                "price": price,
                "stock": stock,
                "bundle_eligible": bundle_eligible,
            },
        )


def remove_candies(apps, schema_editor):
    Candy = apps.get_model("store", "Candy")
    Candy.objects.filter(name__in=[row[0] for row in CANDIES]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("store", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_candies, remove_candies),
    ]
