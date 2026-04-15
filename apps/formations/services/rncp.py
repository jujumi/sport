import re
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup
from django.utils import timezone

from apps.formations.models import FormationSourceData


@dataclass
class RncpFetchResult:
    rncp_number: str
    url: str
    title: str
    html: str
    sections: dict


SECTION_LABELS = (
    "Competences attestees :",
    "Modalites d'evaluation :",
    "Secteurs d'activite et types d'emplois accessibles par le detenteur du titre :",
    "Activites visees :",
)


COMPETENCE_SPLIT_PATTERN = re.compile(
    r"(?=(?:Se |Identifier |Repérer |Reperer |Formuler |Planifier |Suivre |Remplir |Analyser |Restituer |Communiquer |Adapter |Sélectionner |Selectionner |Rédiger |Rediger |Définir |Definir |Choisir |Préparer |Preparer |Accueillir |Recueillir |Animer |Accompagner |Évaluer |Evaluer |Réaliser |Realiser |Construire |Diffuser |Réguler |Reguler |Organiser |Prévoir |Prevoir |Instaurer |Développer |Developper ))"
)


def _normalize_text(value: str) -> str:
    return (
        (value or "")
        .replace("é", "e")
        .replace("è", "e")
        .replace("ê", "e")
        .replace("ë", "e")
        .replace("à", "a")
        .replace("â", "a")
        .replace("î", "i")
        .replace("ï", "i")
        .replace("ô", "o")
        .replace("ù", "u")
        .replace("û", "u")
        .replace("ç", "c")
        .replace("’", "'")
        .replace("\xa0", " ")
    )


def _compact(value: str) -> str:
    return " ".join((value or "").split())


def _extract_sections(text: str) -> dict:
    compact = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    normalized = _normalize_text(compact)
    sections = {}

    for index, label in enumerate(SECTION_LABELS):
        start = normalized.find(label)
        if start == -1:
            continue
        next_positions = [
            normalized.find(next_label, start + len(label))
            for next_label in SECTION_LABELS[index + 1 :]
            if normalized.find(next_label, start + len(label)) != -1
        ]
        end = min(next_positions) if next_positions else len(normalized)
        sections[label] = compact[start + len(label) : end].strip(" :\n")

    return sections


def _split_competence_items(value: str) -> list[str]:
    text = _compact(value)
    if not text:
        return []

    parts = [item.strip(" -•\n") for item in COMPETENCE_SPLIT_PATTERN.split(text) if item.strip(" -•\n")]
    if len(parts) <= 1:
        return [text]
    return parts


def _extract_evaluation_blocks_from_tables(soup: BeautifulSoup, rncp_number: str) -> list[dict]:
    prefix = f"RNCP{rncp_number}BC"
    blocks = []

    for title_node in soup.select("p.text--fcpt-certification__title"):
        title = _compact(title_node.get_text(" ", strip=True))
        if not title.startswith(prefix):
            continue

        table = title_node.find_next("table")
        if not table:
            continue

        cells = table.find_all("td")
        if len(cells) < 2:
            continue

        block_code, block_label = (title.split(" - ", 1) + [""])[:2]
        skills_text = _compact(cells[0].get_text(" ", strip=True))
        modalities = _compact(cells[1].get_text(" ", strip=True))
        blocks.append(
            {
                "code": block_code,
                "block": block_label or title,
                "items": _split_competence_items(skills_text),
                "skills_text": skills_text,
                "modalities": modalities,
                "criteria": "",
            }
        )

    return blocks


def _build_evaluation_blocks(competences_text: str, modalities_text: str) -> list[dict]:
    if not competences_text:
        return []

    items = _split_competence_items(competences_text)
    return [
        {
            "code": "",
            "block": "Bloc principal",
            "items": items,
            "skills_text": _compact(competences_text),
            "modalities": _compact(modalities_text),
            "criteria": "",
        }
    ]


def fetch_rncp_page(rncp_number: str) -> RncpFetchResult:
    url = f"https://www.francecompetences.fr/recherche/rncp/{rncp_number}/"
    response = requests.get(url, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    title = (soup.title.string or "").strip() if soup.title else ""
    certification_title = ""
    heading = soup.select_one("h2")
    if heading:
        certification_title = _compact(heading.get_text(" ", strip=True))
    text = soup.get_text("\n", strip=True)
    sections = _extract_sections(text)
    evaluation_blocks = _extract_evaluation_blocks_from_tables(soup, rncp_number) or _build_evaluation_blocks(
        sections.get("Competences attestees :", ""),
        sections.get("Modalites d'evaluation :", ""),
    )
    sections["certification_title"] = certification_title
    sections["evaluation_blocks"] = evaluation_blocks
    return RncpFetchResult(rncp_number=rncp_number, url=url, title=title, html=response.text, sections=sections)


def sync_formation_rncp(formation):
    result = fetch_rncp_page(formation.rncp_number)
    source_data, _ = FormationSourceData.objects.get_or_create(formation=formation)
    source_data.rncp_raw = result.sections
    source_data.rncp_html_cache = result.html
    source_data.evaluation_blocks = result.sections.get("evaluation_blocks", [])
    source_data.save(update_fields=["rncp_raw", "rncp_html_cache", "evaluation_blocks", "updated_at"])
    formation.synced_from_rncp_at = timezone.now()
    formation.save(update_fields=["synced_from_rncp_at", "updated_at"])
    return result
