from django.core.management.base import BaseCommand, CommandError

from apps.formations.models import Formation, FormationSourceData
from apps.formations.services.ai import generate_ai_drafts


class Command(BaseCommand):
    help = "Genere des brouillons IA pour une fiche."

    def add_arguments(self, parser):
        parser.add_argument("slug")

    def handle(self, *args, **options):
        formation = Formation.objects.filter(slug=options["slug"]).first()
        if not formation:
            raise CommandError("Formation introuvable.")

        source_data, _ = FormationSourceData.objects.get_or_create(formation=formation)
        result = generate_ai_drafts(source_data)
        mode = "OpenAI" if result["used_openai"] else "heuristique"
        self.stdout.write(self.style.SUCCESS(f"Brouillons IA generes ({mode})."))
