from textwrap import shorten

from apps.formations.defaults import DEFAULT_MASTER_LAYOUT, DEFAULT_STYLE_TOKENS

from .layout import merge_page_definitions
from .normalization import build_program_data


def _pick(*values):
    for value in values:
        if value:
            return value
    return ""


def _sheet_value(sheet_raw, key):
    struck = set(sheet_raw.get("__struck_fields__", []))
    if key in struck:
        return ""
    return sheet_raw.get(key, "")


def _manual_value(manual, key, fallback):
    value = manual.get(key)
    return value if value not in (None, "") else fallback


def build_document_context(formation):
    source = getattr(formation, "source_data", None)
    overrides = getattr(formation, "overrides", None)
    master = formation.master_template

    sheet_raw = source.sheet_raw if source else {}
    rncp_raw = source.rncp_raw if source else {}
    manual = overrides.manual_overrides if overrides else {}
    evaluation_blocks = manual.get("evaluation_blocks") or (source.evaluation_blocks if source else [])
    program = build_program_data(formation)

    summary = _pick(
        manual.get("summary"),
        source.ai_drafts.get("summary") if source else "",
        _sheet_value(sheet_raw, "objectifs"),
        program.get("job_summary"),
    )
    summary = shorten(summary.replace("\n", " "), width=520, placeholder="...")
    page_definitions = merge_page_definitions(
        master.page_definitions if master else {},
        overrides.layout_overrides if overrides else {},
        DEFAULT_MASTER_LAYOUT,
    )
    style_tokens = {**DEFAULT_STYLE_TOKENS, **((master.style_tokens if master else {}) or {})}
    level = _manual_value(manual, "level", _sheet_value(sheet_raw, "niveau"))
    duration = _manual_value(manual, "duration", _sheet_value(sheet_raw, "duree"))
    start_date = _manual_value(manual, "start_date", _sheet_value(sheet_raw, "dates_rentree"))
    rncp_label = _manual_value(manual, "rncp_label", formation.rncp_number)

    return {
        "formation": formation,
        "master": master,
        "title": _pick(manual.get("title"), _sheet_value(sheet_raw, "intitule"), formation.name),
        "subtitle": _pick(
            manual.get("subtitle"),
            _sheet_value(sheet_raw, "niveau"),
            f"RNCP {formation.rncp_number}" if formation.rncp_number else "",
        ),
        "summary": summary,
        "highlights": [
            ("Niveau", _pick(level, "Niveau a completer")),
            ("Duree", _pick(duration, "A preciser")),
            ("Rentree", _pick(start_date, "A preciser")),
            ("RNCP", rncp_label or "Non renseigne"),
        ],
        "highlight_values": {
            "level": level,
            "duration": duration,
            "start_date": start_date,
            "rncp_label": rncp_label,
        },
        "skills_text": _pick(
            manual.get("skills"),
            _sheet_value(sheet_raw, "competences"),
            rncp_raw.get("Competences attestees :"),
            "Bloc competences a enrichir.",
        ),
        "sheet_raw": sheet_raw,
        "evaluation_blocks": evaluation_blocks,
        "page_definitions": page_definitions,
        "style_tokens": style_tokens,
        "program": program,
    }
