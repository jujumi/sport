from django.core.management.base import BaseCommand, CommandError

from apps.formations.models import Formation
from apps.formations.services.rncp import sync_formation_rncp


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

        sync_formation_rncp(formation)
        self.stdout.write(self.style.SUCCESS(f"RNCP synchronise pour {formation.name}"))
