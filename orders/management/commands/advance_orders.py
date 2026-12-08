from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from orders.models import Order


class Command(BaseCommand):
    help = "Advance orders whose current status is old enough."

    def add_arguments(self, parser):
        parser.add_argument(
            "--minutes",
            type=int,
            default=60,
            help="Minimum age in minutes of the current status (default: 60).",
        )

    def handle(self, *args, **options):
        minutes = options["minutes"]
        if minutes < 0:
            raise CommandError("--minutes must be zero or greater.")

        cutoff = timezone.now() - timedelta(minutes=minutes)
        eligible_statuses = (Order.Status.CREATED, Order.Status.SHIPPED)
        orders = Order.objects.filter(status__in=eligible_statuses).prefetch_related(
            "status_history"
        )
        advanced = 0

        for order in orders:
            history = list(order.status_history.all())
            last_changed = history[-1].created_at if history else order.created_at
            if last_changed < cutoff:
                order.advance()
                advanced += 1

        self.stdout.write(self.style.SUCCESS(f"Advanced {advanced} order(s)."))
