from django.core.management.base import BaseCommand

from apps.formations.services.sheet import sync_google_sheet


class Command(BaseCommand):
    help = "Synchronise les formations depuis le Google Sheet."

    def handle(self, *args, **options):
        result = sync_google_sheet()
        self.stdout.write(
            self.style.SUCCESS(
                f"Google Sheet synchronise: {result.created} creees, {result.updated} mises a jour, {result.skipped} ignorees."
            )
        )
