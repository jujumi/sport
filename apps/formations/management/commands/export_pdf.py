from django.core.management.base import BaseCommand, CommandError

from apps.formations.models import Formation
from apps.formations.services.export import export_formation_pdf


class Command(BaseCommand):
    help = "Exporte une formation en PDF."

    def add_arguments(self, parser):
        parser.add_argument("slug")

    def handle(self, *args, **options):
        formation = Formation.objects.filter(slug=options["slug"]).first()
        if not formation:
            raise CommandError("Formation introuvable.")
        path, record = export_formation_pdf(formation)
        self.stdout.write(self.style.SUCCESS(f"PDF genere: {path} (record {record.id})"))
