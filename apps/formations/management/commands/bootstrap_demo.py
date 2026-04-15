from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.text import slugify

from apps.formations.defaults import DEFAULT_MASTER_LAYOUT, DEFAULT_STYLE_TOKENS
from apps.formations.models import Formation, FormationOverride, FormationSourceData, MasterTemplate


class Command(BaseCommand):
    help = "Initialise un master et une formation de demonstration."

    def handle(self, *args, **options):
        master, _ = MasterTemplate.objects.get_or_create(
            name="Master premium V1",
            defaults={
                "is_active": True,
                "page_definitions": DEFAULT_MASTER_LAYOUT,
                "style_tokens": DEFAULT_STYLE_TOKENS,
            },
        )

        formation, created = Formation.objects.get_or_create(
            slug=slugify("TP Animateur Loisir Tourisme"),
            defaults={
                "name": "TP Animateur Loisir Tourisme",
                "rncp_number": "38662",
                "status": Formation.Status.ENRICHED,
                "master_template": master,
                "synced_from_sheet_at": timezone.now(),
            },
        )
        FormationSourceData.objects.get_or_create(
            formation=formation,
            defaults={
                "sheet_raw": {
                    "intitule": formation.name,
                    "niveau": "Niveau 4",
                    "rythme": "Alternance",
                    "ville": "Lyon",
                },
                "ai_drafts": {},
            },
        )
        FormationOverride.objects.get_or_create(formation=formation)
        self.stdout.write(self.style.SUCCESS("Bootstrap demo pret."))
        if created:
            self.stdout.write(f"Formation creee: {formation.name}")
