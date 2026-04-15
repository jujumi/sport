from pathlib import Path

from django.core.management.base import BaseCommand

from apps.formations.services.sheet import download_google_sheet_snapshot


class Command(BaseCommand):
    help = "Telecharge un snapshot local du Google Sheet au format xlsx."

    def add_arguments(self, parser):
        parser.add_argument("--output", dest="output")

    def handle(self, *args, **options):
        output = options.get("output")
        path = download_google_sheet_snapshot(destination=output)
        self.stdout.write(self.style.SUCCESS(f"Snapshot Sheet enregistre: {Path(path)}"))
