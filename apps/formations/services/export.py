from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string
from django.utils import timezone
from playwright.sync_api import sync_playwright

from apps.formations.models import ExportRecord

from .document import build_document_context


def export_formation_pdf(formation):
    context = build_document_context(formation)
    html = render_to_string("formations/export/document.html", context)

    export_dir = Path(settings.MEDIA_ROOT) / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{timezone.now():%Y%m%d-%H%M%S}-{formation.slug}.pdf"
    path = export_dir / filename

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.set_content(html, wait_until="networkidle")
        page.pdf(
            path=str(path),
            format="A4",
            print_background=True,
            margin={"top": "0mm", "right": "0mm", "bottom": "0mm", "left": "0mm"},
        )
        browser.close()

    record = ExportRecord.objects.create(formation=formation, file_path=str(path))
    formation.exported_at = timezone.now()
    formation.save(update_fields=["exported_at", "updated_at"])
    return path, record
