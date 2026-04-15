from pathlib import Path

from django.core.management.base import BaseCommand

from apps.formations.models import Formation
from apps.formations.services.ai import generate_ai_drafts
from apps.formations.services.export import export_formation_pdf
from apps.formations.services.rncp import sync_formation_rncp
from apps.formations.services.sheet import download_google_sheet_snapshot, sync_google_sheet_from_source


class Command(BaseCommand):
    help = "Construit en lot les fiches programmes a partir d'un snapshot du Sheet."

    def add_arguments(self, parser):
        parser.add_argument("--file", dest="sheet_file")
        parser.add_argument("--download-snapshot", action="store_true")
        parser.add_argument("--limit", type=int)
        parser.add_argument("--only", nargs="*")
        parser.add_argument("--skip-rncp", action="store_true")
        parser.add_argument("--skip-ai", action="store_true")
        parser.add_argument("--skip-export", action="store_true")

    def handle(self, *args, **options):
        snapshot_path = options.get("sheet_file")
        if options.get("download_snapshot"):
            snapshot_path = str(download_google_sheet_snapshot(destination=snapshot_path))
            self.stdout.write(self.style.SUCCESS(f"Snapshot utilise: {snapshot_path}"))

        result = sync_google_sheet_from_source(snapshot_path=snapshot_path)
        self.stdout.write(
            self.style.SUCCESS(
                f"Import termine: {result.created} creees, {result.updated} mises a jour, {result.skipped} ignorees."
            )
        )

        queryset = Formation.objects.select_related("source_data", "overrides", "master_template").order_by("name")
        if options.get("only"):
            queryset = queryset.filter(slug__in=options["only"])
        if options.get("limit"):
            queryset = queryset[: options["limit"]]

        built = 0
        errors = []
        for formation in queryset:
            try:
                if formation.rncp_number and not options.get("skip_rncp"):
                    sync_formation_rncp(formation)

                if not options.get("skip_ai") and hasattr(formation, "source_data"):
                    generate_ai_drafts(formation.source_data)

                if not options.get("skip_export"):
                    path, _record = export_formation_pdf(formation)
                    self.stdout.write(self.style.SUCCESS(f"[OK] {formation.slug} -> {Path(path).name}"))
                else:
                    self.stdout.write(self.style.SUCCESS(f"[OK] {formation.slug}"))
                built += 1
            except Exception as exc:
                errors.append((formation.slug, str(exc)))
                self.stdout.write(self.style.ERROR(f"[KO] {formation.slug} -> {exc}"))

        self.stdout.write(self.style.SUCCESS(f"Batch termine: {built} fiches traitees."))
        if errors:
            self.stdout.write(self.style.WARNING(f"{len(errors)} erreurs detectees."))
            for slug, message in errors[:20]:
                self.stdout.write(self.style.WARNING(f"- {slug}: {message}"))
