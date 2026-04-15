from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from pathlib import Path

import requests
from django.conf import settings
from django.utils import timezone
from django.utils.text import slugify
from openpyxl import load_workbook

from apps.formations.models import Formation, FormationOverride, FormationSourceData, MasterTemplate

SHEET_EXPORT_URL = "https://docs.google.com/spreadsheets/d/1Edef_DUjArzvRMZ0qLv7dEOjsUwzFIS5/export?format=xlsx"
SHEET_NAME = "Liste des formations"

HEADER_KEY_MAP = {
    "Intitulé de la formation": "intitule",
    "Niveau diplôme": "niveau",
    "Etat de la formation": "etat_formation",
    "STATUT : Page": "statut_page",
    "Mise en forme homogène": "mise_en_forme_homogene",
    "Optimisation SEO": "optimisation_seo",
    "STATUT : Contenu": "statut_contenu",
    "Abréviation": "abreviation",
    "Code diplôme": "code_diplome",
    "Code RNCP": "code_rncp",
    "Certificateur(s)": "certificateurs",
    "Code NSF (ne pas mettre sur le site)": "code_nsf",
    "Date d'enregistrement de la fiche": "date_enregistrement",
    "Date d'échéance de l'enregistrement": "date_echeance",
    "Site de formation": "site_formation",
    "ID formation": "id_formation",
    "OF WP formulaire": "of_wp_formulaire",
    "Dates de rentrée": "dates_rentree",
    "Durée de la formation": "duree",
    "Conditions tarifaires": "conditions_tarifaires",
    "Modalités de recrutement et délais d'accès": "modalites_recrutement",
    "Objectifs de la formation": "objectifs",
    "Aptitudes": "aptitudes",
    "Prérequis": "prerequis",
    "Modalités d'évaluation": "modalites_evaluation",
    "Secteurs d'activités": "secteurs_activites",
    "Types d'emplois accessibles": "types_emplois",
    "Poursuite d'études": "poursuite_etudes",
    "Compétences": "competences",
    "Domaine": "domaine",
    "Plaquette": "plaquette",
    "Fiche programme": "fiche_programme",
    "Etat": "etat",
}

UFA_KEYS = ("site_formation", "id_formation", "of_wp_formulaire")


@dataclass
class SheetSyncResult:
    created: int = 0
    updated: int = 0
    skipped: int = 0


def _serialize_value(value):
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, bool):
        return value
    if value is None:
        return ""
    return str(value).strip()


def _unique_slug(name: str, current_id: int | None = None) -> str:
    base = slugify(name) or "formation"
    candidate = base
    index = 2
    while Formation.objects.exclude(pk=current_id).filter(slug=candidate).exists():
        candidate = f"{base}-{index}"
        index += 1
    return candidate


def _build_merged_lookup(sheet):
    merged_lookup = {}
    for merged_range in sheet.merged_cells.ranges:
        anchor = (merged_range.min_row, merged_range.min_col)
        for row in range(merged_range.min_row, merged_range.max_row + 1):
            for col in range(merged_range.min_col, merged_range.max_col + 1):
                merged_lookup[(row, col)] = anchor
    return merged_lookup


def _effective_cell(sheet, row_idx: int, col_idx: int, merged_lookup: dict):
    anchor = merged_lookup.get((row_idx, col_idx))
    if not anchor:
        return sheet.cell(row_idx, col_idx)
    return sheet.cell(anchor[0], anchor[1])


def _load_workbook_from_bytes(content: bytes):
    return load_workbook(BytesIO(content), data_only=False)


def _load_sheet_rows_from_workbook(workbook):
    sheet = workbook[SHEET_NAME]
    merged_lookup = _build_merged_lookup(sheet)
    headers = [sheet.cell(1, col).value for col in range(1, sheet.max_column + 1)]

    rows = []
    for row_idx in range(2, sheet.max_row + 1):
        values = {}
        struck_fields = []
        has_data = False

        for col_idx, header in enumerate(headers, start=1):
            if not header:
                continue
            cell = _effective_cell(sheet, row_idx, col_idx, merged_lookup)
            raw_value = _serialize_value(cell.value)
            key = HEADER_KEY_MAP.get(header)
            if not key:
                continue
            if raw_value not in ("", None):
                has_data = True
            values[key] = raw_value
            if raw_value not in ("", None) and cell.font and cell.font.strike:
                struck_fields.append(key)

        if not has_data:
            continue

        values["__sheet_name__"] = SHEET_NAME
        values["__sheet_row__"] = row_idx
        values["__struck_fields__"] = struck_fields
        rows.append(values)

    return rows


def _download_sheet_bytes() -> bytes:
    response = requests.get(SHEET_EXPORT_URL, timeout=45)
    response.raise_for_status()
    return response.content


def download_google_sheet_snapshot(destination: str | Path | None = None) -> Path:
    content = _download_sheet_bytes()
    if destination:
        path = Path(destination)
    else:
        snapshot_dir = Path(settings.BASE_DIR) / "data" / "sheet_snapshots"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        path = snapshot_dir / f"google-sheet-{timezone.now():%Y%m%d-%H%M%S}.xlsx"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def _load_sheet_rows(snapshot_path: str | Path | None = None):
    if snapshot_path:
        workbook = _load_workbook_from_bytes(Path(snapshot_path).read_bytes())
    else:
        workbook = _load_workbook_from_bytes(_download_sheet_bytes())
    return _load_sheet_rows_from_workbook(workbook)


def _group_key(row: dict) -> tuple[str, str]:
    return (row.get("code_rncp", "").strip(), row.get("intitule", "").strip())


def _group_rows(rows: list[dict]) -> list[dict]:
    if not rows:
        return []

    groups = []
    current_group = []
    current_key = None

    for row in rows:
        key = _group_key(row)
        if current_group and key != current_key:
            groups.append(current_group)
            current_group = []
        current_group.append(row)
        current_key = key

    if current_group:
        groups.append(current_group)

    combined_rows = []
    for group in groups:
        base = {**group[0]}
        base["__group_rows__"] = [row["__sheet_row__"] for row in group]
        base["__struck_fields__"] = sorted({field for row in group for field in row.get("__struck_fields__", [])})

        ufa = []
        seen = set()
        for row in group:
            label = row.get("site_formation", "").strip()
            if not label:
                continue
            item = {
                "site_formation": label,
                "id_formation": _serialize_value(row.get("id_formation")),
                "of_wp_formulaire": row.get("of_wp_formulaire", "").strip(),
                "__sheet_row__": row["__sheet_row__"],
            }
            key = tuple(item.get(field, "") for field in UFA_KEYS)
            if key in seen:
                continue
            seen.add(key)
            ufa.append(item)

        base["ufa"] = ufa
        base["site_formations"] = [item["site_formation"] for item in ufa]
        combined_rows.append(base)

    return combined_rows


def _pick_formation(row: dict) -> Formation | None:
    rncp = row.get("code_rncp", "").strip()
    if rncp:
        formation = Formation.objects.filter(rncp_number=rncp).first()
        if formation:
            return formation

    title = row.get("intitule", "").strip()
    if title:
        return Formation.objects.filter(name=title).first()
    return None


def sync_google_sheet(master: MasterTemplate | None = None) -> SheetSyncResult:
    return sync_google_sheet_from_source(master=master)


def sync_google_sheet_from_source(
    master: MasterTemplate | None = None,
    snapshot_path: str | Path | None = None,
) -> SheetSyncResult:
    master = master or MasterTemplate.get_active()
    result = SheetSyncResult()

    for row in _group_rows(_load_sheet_rows(snapshot_path=snapshot_path)):
        title = row.get("intitule", "").strip()
        if not title:
            result.skipped += 1
            continue
        if "intitule" in row.get("__struck_fields__", []):
            result.skipped += 1
            continue

        formation = _pick_formation(row)
        created = formation is None
        if created:
            formation = Formation(master_template=master)

        formation.name = title
        formation.slug = _unique_slug(title, formation.pk)
        formation.rncp_number = row.get("code_rncp", "").strip()
        formation.master_template = formation.master_template or master
        formation.status = Formation.Status.TO_REVIEW
        formation.synced_from_sheet_at = timezone.now()
        formation.save()

        source_data, _ = FormationSourceData.objects.get_or_create(formation=formation)
        existing = source_data.sheet_raw or {}
        source_data.sheet_raw = {
            **existing,
            **row,
        }
        source_data.save(update_fields=["sheet_raw", "updated_at"])
        FormationOverride.objects.get_or_create(formation=formation)

        if created:
            result.created += 1
        else:
            result.updated += 1

    return result
