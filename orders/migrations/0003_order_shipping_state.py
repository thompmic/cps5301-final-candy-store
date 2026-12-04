from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0002_orderitem"),
    ]

    operations = [
        # I gave existing orders an empty state (default="") just for this
        # migration, then dropped the default, so new orders must have one.
        migrations.AddField(
            model_name="order",
            name="shipping_state",
            field=models.CharField(default="", max_length=2),
            preserve_default=False,
        ),
    ]
