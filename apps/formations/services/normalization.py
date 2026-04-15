from __future__ import annotations

import re
from textwrap import shorten

from apps.formations.defaults import LEGAL_FOOTER_TEMPLATE, STATIC_ACCESSIBILITY_TEXT, STATIC_EQUIVALENCES_TEXT


COMPETENCE_TITLE_PATTERN = re.compile(r"^(?:UC\d+\s*:|CCP\d+\s*:|RNCP\S+\s*-|[^-•\n].{6,}:\s*)$")
STRIP_CODE_ROME_PATTERN = re.compile(r"\n*\s*Code\(s\)\s+ROME\s*:.*$", re.IGNORECASE | re.DOTALL)

APTITUDE_RULES = (
    ("condition physique", "Bonne condition physique"),
    ("autonom", "Autonomie"),
    ("creativ", "Creativite"),
    ("presentation", "Bonne presentation"),
    ("equipe", "Esprit d'equipe"),
    ("collectif", "Esprit d'equipe"),
    ("anglais", "Aisance en anglais"),
    ("organis", "Sens de l'organisation"),
    ("commun", "Aisance relationnelle"),
    ("adapt", "Adaptabilite"),
    ("rigueur", "Rigueur"),
)


def _compact(value: str) -> str:
    return " ".join((value or "").replace("\xa0", " ").split())


def _clean_multiline(value: str) -> str:
    return "\n".join(line.strip() for line in (value or "").replace("\r", "").splitlines() if line.strip())


def _truncate(value: str, width: int) -> str:
    return shorten(_compact(value), width=width, placeholder="...")


def _strip_after_code_rome(value: str) -> str:
    return _clean_multiline(STRIP_CODE_ROME_PATTERN.sub("", value or ""))


def _dedupe(values: list[str]) -> list[str]:
    seen = set()
    result = []
    for value in values:
        cleaned = _compact(value)
        if not cleaned or cleaned in seen:
            continue
        seen.add(cleaned)
        result.append(cleaned)
    return result


def _derive_aptitudes(*sources: str) -> str:
    haystack = " ".join(_compact(source).lower() for source in sources if source)
    selected = []
    for needle, label in APTITUDE_RULES:
        if needle in haystack and label not in selected:
            selected.append(label)
        if len(selected) >= 5:
            break
    if not selected:
        selected = ["Autonomie", "Rigueur", "Adaptabilite"]
    return " - ".join(selected)


def _parse_sheet_competence_blocks(value: str) -> list[dict]:
    lines = [line.strip() for line in (value or "").replace("\r", "").splitlines() if line.strip()]
    blocks = []
    current = None

    for line in lines:
        if COMPETENCE_TITLE_PATTERN.match(line) and not line.startswith(("-", "•")):
            title = line.rstrip(":").strip()
            title = re.sub(r"^(?:UC\d+\s*:|CCP\d+\s*:)\s*", "", title).strip()
            current = {"title": title, "bullets": []}
            blocks.append(current)
            continue

        if line.startswith(("-", "•")):
            bullet = line.lstrip("-• ").strip()
            if current:
                current["bullets"].append(bullet)
            continue

        if current:
            current["bullets"].append(line)

    normalized = []
    for block in blocks:
        bullets = [item for item in block["bullets"] if item]
        if not block["title"] or not bullets:
            continue
        normalized.append(
            {
                "title": _truncate(block["title"], 200),
                "full_title": block["title"],
                "bullets": bullets,
            }
        )
    return normalized


def _build_competence_blocks(sheet_raw: dict, rncp_raw: dict) -> list[dict]:
    sheet_blocks = _parse_sheet_competence_blocks(sheet_raw.get("competences", ""))
    if sheet_blocks:
        return sheet_blocks

    blocks = []
    for block in rncp_raw.get("evaluation_blocks", []):
        title = block.get("block") or ""
        blocks.append(
            {
                "title": _truncate(title, 200),
                "full_title": title,
                "bullets": [item for item in block.get("items", []) if item],
            }
        )
    return blocks


def _site_entries(sheet_raw: dict) -> list[dict]:
    entries = []
    ufa_rows = sheet_raw.get("ufa", []) or []
    for item in ufa_rows:
        label = _compact(item.get("site_formation", ""))
        if not label:
            continue
        entries.append(
            {
                "label": label,
                "id_formation": _compact(str(item.get("id_formation", ""))),
                "of_wp_formulaire": _compact(item.get("of_wp_formulaire", "")),
            }
        )
    if not entries and sheet_raw.get("site_formation"):
        entries.append(
            {
                "label": _compact(sheet_raw.get("site_formation", "")),
                "id_formation": _compact(str(sheet_raw.get("id_formation", ""))),
                "of_wp_formulaire": _compact(sheet_raw.get("of_wp_formulaire", "")),
            }
        )
    unique = []
    seen = set()
    for entry in entries:
        key = (entry["label"], entry["id_formation"], entry["of_wp_formulaire"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(entry)
    return unique


def build_program_data(formation) -> dict:
    source = getattr(formation, "source_data", None)
    overrides = getattr(formation, "overrides", None)
    sheet_raw = source.sheet_raw if source else {}
    rncp_raw = source.rncp_raw if source else {}
    ai_drafts = source.ai_drafts if source else {}
    manual = overrides.manual_overrides if overrides else {}

    competence_blocks = manual.get("competence_blocks") or _build_competence_blocks(sheet_raw, rncp_raw)
    aptitude_label = manual.get("aptitudes_text") or ai_drafts.get("aptitudes") or _derive_aptitudes(
        rncp_raw.get("Activites visees :"),
        sheet_raw.get("objectifs"),
        sheet_raw.get("competences"),
    )
    rncp_code = formation.rncp_number or sheet_raw.get("code_rncp") or ""
    job_summary = manual.get("job_summary") or ai_drafts.get("job_summary") or _truncate(
        rncp_raw.get("Activites visees :") or sheet_raw.get("objectifs") or "",
        520,
    )
    site_entries = _site_entries(sheet_raw)
    manual_locations = _clean_multiline(manual.get("locations_text", ""))

    return {
        "hero_title": manual.get("title") or rncp_raw.get("certification_title") or sheet_raw.get("intitule") or formation.name,
        "hero_level": manual.get("level") or sheet_raw.get("niveau") or "",
        "hero_rncp": manual.get("rncp_label") or rncp_code,
        "hero_rncp_label": (
            manual.get("rncp_notice")
            or (f"Titre inscrit au RNCP (fiche {rncp_code})" if rncp_code else "Titre inscrit au RNCP")
        ),
        "objectives_title": "OBJECTIFS DE LA FORMATION",
        "objectives_text": manual.get("objectives_text")
        or _clean_multiline(sheet_raw.get("objectifs"))
        or _truncate(rncp_raw.get("Activites visees :") or "", 560),
        "aptitudes_text": aptitude_label,
        "competence_blocks": competence_blocks,
        "formation_title": "FORMATION",
        "duration_text": manual.get("duration_text") or sheet_raw.get("duree") or "",
        "start_dates_text": manual.get("start_date") or sheet_raw.get("dates_rentree") or "",
        "location_lines": manual_locations.splitlines() if manual_locations else [entry["label"] for entry in site_entries],
        "pricing_text": manual.get("pricing_text") or _clean_multiline(sheet_raw.get("conditions_tarifaires")),
        "prerequisites_title": "PRE-REQUIS",
        "prerequisites_text": manual.get("prerequisites_text") or _clean_multiline(sheet_raw.get("prerequis")),
        "recruitment_title": "MODALITE DE RECRUTEMENT ET DELAIS D'ACCES",
        "recruitment_text": manual.get("recruitment_text") or _clean_multiline(sheet_raw.get("modalites_recrutement")),
        "opportunities_title": "DEBOUCHES",
        "job_summary": job_summary,
        "posts_text": manual.get("posts_text") or _strip_after_code_rome(sheet_raw.get("types_emplois")),
        "sectors_text": manual.get("sectors_text") or _clean_multiline(sheet_raw.get("secteurs_activites")),
        "further_study_text": manual.get("further_study_text") or _clean_multiline(sheet_raw.get("poursuite_etudes")),
        "equivalences_text": manual.get("equivalences_text") or STATIC_EQUIVALENCES_TEXT,
        "accessibility_title": "ACCESSIBILITE AUX PUBLICS EN SITUATION DE HANDICAP",
        "accessibility_text": manual.get("accessibility_text") or STATIC_ACCESSIBILITY_TEXT,
        "evaluation_title": "MODALITES D'EVALUATION",
        "legal_footer": LEGAL_FOOTER_TEMPLATE.format(date=formation.updated_at.strftime("%d-%m-%Y")),
    }
