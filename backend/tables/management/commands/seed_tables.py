from django.core.management.base import BaseCommand
from tables.models import Table


class Command(BaseCommand):
    help = "Seed 8 tables (number 1-8). Re-running never duplicates."

    def handle(self, *args, **options):
        created = 0
        for number in range(1, 9):
            _table, was_created = Table.objects.get_or_create(
                number=number,
                defaults={"label": f"Table {number}", "active": True},
            )
            if was_created:
                created += 1
        self.stdout.write(
            self.style.SUCCESS(f"Tables ensured (8 total, {created} newly created).")
        )
