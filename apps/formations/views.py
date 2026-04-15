import json
from pathlib import Path

from django.contrib import messages
from django.http import FileResponse
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .defaults import DEFAULT_MASTER_LAYOUT, DEFAULT_STYLE_TOKENS
from .models import Formation, FormationOverride, FormationSourceData, MasterTemplate
from .services.ai import generate_ai_drafts
from .services.document import build_document_context
from .services.export import export_formation_pdf
from .services.layout import resolve_page_definitions
from .services.normalization import build_program_data
from .services.rncp import fetch_rncp_page
from .services.sheet import sync_google_sheet


def _coerce_float(value, fallback):
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return fallback


def _build_evaluation_overrides(request: HttpRequest) -> list[dict]:
    blocks = request.POST.getlist("evaluation_block")
    items = request.POST.getlist("evaluation_items")
    modalities = request.POST.getlist("evaluation_modalities")
    criteria = request.POST.getlist("evaluation_criteria")

    rows = []
    total = max(len(blocks), len(items), len(modalities), len(criteria))
    for index in range(total):
        block = (blocks[index] if index < len(blocks) else "").strip()
        item_text = (items[index] if index < len(items) else "").strip()
        modality = (modalities[index] if index < len(modalities) else "").strip()
        criterion = (criteria[index] if index < len(criteria) else "").strip()
        if not any([block, item_text, modality, criterion]):
            continue
        rows.append(
            {
                "code": "",
                "block": block or f"Bloc {index + 1}",
                "items": [line.strip() for line in item_text.splitlines() if line.strip()],
                "skills_text": item_text.replace("\r", "").strip(),
                "modalities": modality,
                "criteria": criterion,
                "criteria_origin": "manual",
            }
        )
    return rows


def _master_editor_pages(master: MasterTemplate) -> list[dict]:
    return resolve_page_definitions(master.page_definitions, DEFAULT_MASTER_LAYOUT)


def _get_or_create_master():
    master = MasterTemplate.get_active()
    if master:
        return master
    return MasterTemplate.objects.create(
        name="Master premium V1",
        is_active=True,
        page_definitions=DEFAULT_MASTER_LAYOUT,
        style_tokens=DEFAULT_STYLE_TOKENS,
    )


def home(request: HttpRequest) -> HttpResponse:
    return redirect("formations:catalog")


def catalog(request: HttpRequest) -> HttpResponse:
    master = _get_or_create_master()
    formations = Formation.objects.select_related("source_data", "overrides", "master_template")
    return render(request, "formations/catalog.html", {"formations": formations, "master": master})


def studio(request: HttpRequest, slug: str) -> HttpResponse:
    formation = get_object_or_404(
        Formation.objects.select_related("source_data", "overrides", "master_template"),
        slug=slug,
    )
    master = formation.master_template or _get_or_create_master()
    source_data, _ = FormationSourceData.objects.get_or_create(formation=formation)
    overrides, _ = FormationOverride.objects.get_or_create(formation=formation)
    if request.method == "POST":
        layout_payload = request.POST.get("layout_json", "").strip()
        if layout_payload:
            try:
                overrides.layout_overrides = json.loads(layout_payload)
            except json.JSONDecodeError:
                messages.error(request, "Le JSON de mise en page est invalide.")
                return redirect("formations:studio", slug=formation.slug)

        evaluation_overrides = _build_evaluation_overrides(request)
        override_keys = (
            "title",
            "subtitle",
            "summary",
            "skills",
            "level",
            "duration",
            "start_date",
            "rncp_label",
            "objectives_text",
            "aptitudes_text",
            "duration_text",
            "locations_text",
            "pricing_text",
            "prerequisites_text",
            "recruitment_text",
            "job_summary",
            "posts_text",
            "sectors_text",
            "further_study_text",
            "accessibility_text",
            "equivalences_text",
        )
        next_manual = {**(overrides.manual_overrides or {})}
        for key in override_keys:
            next_manual[key] = request.POST.get(key, "").strip()
        overrides.manual_overrides = {
            **next_manual,
            "evaluation_blocks": evaluation_overrides,
        }
        overrides.save(update_fields=["manual_overrides", "layout_overrides", "updated_at"])
        messages.success(request, "Overrides de la fiche enregistres.")
        return redirect("formations:studio", slug=formation.slug)
    document = build_document_context(formation)
    program = build_program_data(formation)
    page_definitions_json = json.dumps(document["page_definitions"], ensure_ascii=False)
    if request.GET.get("reset_layout") == "1":
        overrides.layout_overrides = {}
        overrides.save(update_fields=["layout_overrides", "updated_at"])
        messages.success(request, "Mise en page locale reinitialisee.")
        return redirect("formations:studio", slug=formation.slug)
    return render(
        request,
        "formations/studio.html",
        {
            "formation": formation,
            "master": master,
            "document": document,
            "struck_fields_json": json.dumps(source_data.sheet_raw.get("__struck_fields__", []), ensure_ascii=False, indent=2),
            "source_data_json": json.dumps(source_data.sheet_raw or {}, ensure_ascii=False, indent=2),
            "rncp_json": json.dumps(source_data.rncp_raw or {}, ensure_ascii=False, indent=2),
            "layout_json": json.dumps(overrides.layout_overrides or {}, ensure_ascii=False, indent=2),
            "page_definitions_json": page_definitions_json,
            "manual_json": json.dumps(overrides.manual_overrides or {}, ensure_ascii=False, indent=2),
            "evaluation_editor_rows": document["evaluation_blocks"] or [{"block": "", "items": [], "modalities": "", "criteria": ""}],
            "program": program,
        },
    )


def master_studio(request: HttpRequest) -> HttpResponse:
    master = _get_or_create_master()
    if request.method == "POST":
        try:
            next_style_tokens = {}
            for key in DEFAULT_STYLE_TOKENS:
                next_style_tokens[key] = request.POST.get(f"style_{key}", "").strip() or DEFAULT_STYLE_TOKENS[key]

            next_pages = []
            for page in _master_editor_pages(master):
                page_number = page.get("number")
                next_blocks = []
                for block in page.get("blocks", []):
                    block_id = block.get("id")
                    prefix = f"block_{page_number}_{block_id}_"
                    next_blocks.append(
                        {
                            **block,
                            "label": request.POST.get(f"{prefix}label", "").strip() or block.get("label", block_id),
                            "x": _coerce_float(request.POST.get(f"{prefix}x"), block.get("x", 0)),
                            "y": _coerce_float(request.POST.get(f"{prefix}y"), block.get("y", 0)),
                            "w": _coerce_float(request.POST.get(f"{prefix}w"), block.get("w", 0)),
                            "h": _coerce_float(request.POST.get(f"{prefix}h"), block.get("h", 0)),
                        }
                    )
                next_pages.append({"number": page_number, "blocks": next_blocks})

            master.page_definitions = {"pages": next_pages}
            master.style_tokens = next_style_tokens
            master.save(update_fields=["page_definitions", "style_tokens", "updated_at"])
            messages.success(request, "Master mis a jour.")
        except (TypeError, ValueError):
            messages.error(request, "Une valeur du master est invalide.")
        return redirect("formations:master")
    return render(
        request,
        "formations/master.html",
        {
            "master": master,
            "page_definitions_json": json.dumps({"pages": _master_editor_pages(master)}, ensure_ascii=False, indent=2),
            "style_tokens_json": json.dumps(master.style_tokens, ensure_ascii=False, indent=2),
            "master_pages": _master_editor_pages(master),
            "style_tokens": {**DEFAULT_STYLE_TOKENS, **(master.style_tokens or {})},
        },
    )


def document_preview(request: HttpRequest, slug: str) -> HttpResponse:
    formation = get_object_or_404(
        Formation.objects.select_related("source_data", "overrides", "master_template"),
        slug=slug,
    )
    if not formation.master_template:
        formation.master_template = _get_or_create_master()
    return render(request, "formations/export/document.html", build_document_context(formation))


def export_pdf(request: HttpRequest, slug: str) -> HttpResponse:
    formation = get_object_or_404(
        Formation.objects.select_related("source_data", "overrides", "master_template"),
        slug=slug,
    )
    if not formation.master_template:
        formation.master_template = _get_or_create_master()
    try:
        path, _record = export_formation_pdf(formation)
    except Exception as exc:
        messages.error(request, f"Export PDF impossible: {exc}")
        return redirect("formations:studio", slug=formation.slug)

    messages.success(request, "PDF genere avec succes.")
    return FileResponse(
        Path(path).open("rb"),
        as_attachment=True,
        filename=Path(path).name,
    )


@require_POST
def sync_sheet_view(request: HttpRequest) -> HttpResponse:
    result = sync_google_sheet(_get_or_create_master())
    messages.success(
        request,
        f"Google Sheet synchronise: {result.created} creees, {result.updated} mises a jour, {result.skipped} ignorees.",
    )
    return redirect("formations:catalog")


@require_POST
def sync_rncp_view(request: HttpRequest, slug: str) -> HttpResponse:
    formation = get_object_or_404(Formation.objects.select_related("source_data"), slug=slug)
    if not formation.rncp_number:
        messages.error(request, "Cette fiche n'a pas de numero RNCP.")
        return redirect("formations:studio", slug=formation.slug)

    result = fetch_rncp_page(formation.rncp_number)
    source_data, _ = FormationSourceData.objects.get_or_create(formation=formation)
    source_data.rncp_raw = result.sections
    source_data.rncp_html_cache = result.html
    source_data.evaluation_blocks = result.sections.get("evaluation_blocks", [])
    source_data.save(update_fields=["rncp_raw", "rncp_html_cache", "evaluation_blocks", "updated_at"])
    from django.utils import timezone

    formation.synced_from_rncp_at = timezone.now()
    formation.save(update_fields=["synced_from_rncp_at", "updated_at"])
    messages.success(request, "RNCP synchronise pour cette fiche.")
    return redirect("formations:studio", slug=formation.slug)


@require_POST
def generate_ai_view(request: HttpRequest, slug: str) -> HttpResponse:
    formation = get_object_or_404(Formation.objects.select_related("source_data"), slug=slug)
    source_data, _ = FormationSourceData.objects.get_or_create(formation=formation)
    result = generate_ai_drafts(source_data)
    mode = "OpenAI" if result["used_openai"] else "heuristique"
    messages.success(request, f"Brouillons IA generes ({mode}).")
    return redirect("formations:studio", slug=formation.slug)
