from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Candy",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("description", models.TextField()),
                ("price", models.DecimalField(decimal_places=2, max_digits=6)),
                ("stock", models.PositiveIntegerField(default=0)),
                (
                    "bundle_eligible",
                    models.BooleanField(
                        default=False,
                        help_text="Every third unit of a bundle-eligible candy is free.",
                    ),
                ),
            ],
            options={
                "verbose_name_plural": "candies",
                "ordering": ["name"],
            },
        ),
    ]
