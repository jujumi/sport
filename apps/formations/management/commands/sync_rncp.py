from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.formations.models import Formation, FormationSourceData
from apps.formations.services.rncp import fetch_rncp_page


class Command(BaseCommand):
    help = "Recupere et stocke les donnees RNCP pour une formation."

    def add_arguments(self, parser):
        parser.add_argument("slug")

    def handle(self, *args, **options):
        formation = Formation.objects.filter(slug=options["slug"]).first()
        if not formation:
            raise CommandError("Formation introuvable.")
        if not formation.rncp_number:
            raise CommandError("La formation n'a pas de numero RNCP.")

        result = fetch_rncp_page(formation.rncp_number)
        source_data, _ = FormationSourceData.objects.get_or_create(formation=formation)
        source_data.rncp_raw = result.sections
        source_data.rncp_html_cache = result.html
        source_data.evaluation_blocks = result.sections.get("evaluation_blocks", [])
        source_data.save(update_fields=["rncp_raw", "rncp_html_cache", "evaluation_blocks", "updated_at"])
        formation.synced_from_rncp_at = timezone.now()
        formation.save(update_fields=["synced_from_rncp_at", "updated_at"])
        self.stdout.write(self.style.SUCCESS(f"RNCP synchronise pour {formation.name}"))
