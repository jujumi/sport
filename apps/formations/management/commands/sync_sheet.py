from django.core.management.base import BaseCommand

from apps.formations.services.sheet import sync_google_sheet_from_source


class Command(BaseCommand):
    help = "Synchronise les formations depuis le Google Sheet."

    def add_arguments(self, parser):
        parser.add_argument("--file", dest="sheet_file")

    def handle(self, *args, **options):
        result = sync_google_sheet_from_source(snapshot_path=options.get("sheet_file"))
        self.stdout.write(
            self.style.SUCCESS(
                f"Google Sheet synchronise: {result.created} creees, {result.updated} mises a jour, {result.skipped} ignorees."
            )
        )
