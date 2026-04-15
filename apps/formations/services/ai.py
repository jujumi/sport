from __future__ import annotations

import json
import os
from textwrap import shorten

import requests

from .normalization import _derive_aptitudes


CRITERIA_RULES = (
    (
        ("valoriser", "communication", "activités et les projets"),
        [
            "- Adéquation des supports de communication aux publics visés et au cadre de la structure.",
            "- Clarté des messages, cohérence éditoriale et qualité de valorisation de l'activité présentée.",
            "- Capacité à justifier les choix de diffusion et à mesurer leur impact sur la mobilisation des publics.",
        ],
    ),
    (
        ("séquences d'animation", "seances d'activités", "séance"),
        [
            "- Cohérence pédagogique de la séquence proposée, de sa progression et de ses modalités d'évaluation.",
            "- Maîtrise de la conduite de séance, de la sécurité et de l'adaptation aux caractéristiques des publics.",
            "- Qualité de l'analyse réflexive sur les effets produits et les améliorations à engager.",
        ],
    ),
    (
        ("vivre ensemble", "autonomie sociale", "temps transitionnels", "phénomènes de groupe", "phenomenes de groupe"),
        [
            "- Pertinence de l'organisation du cadre collectif et des réponses apportées aux situations de vie de groupe.",
            "- Qualité de l'accompagnement relationnel, de la prévention des tensions et de l'inclusion des publics.",
            "- Capacité à expliciter les arbitrages éducatifs et les leviers favorisant l'autonomie sociale.",
        ],
    ),
    (
        ("concevoir", "projet", "organisation de travail"),
        [
            "- Pertinence du diagnostic, des objectifs et de la structuration du projet d'animation.",
            "- Qualité de l'argumentation sur les choix opérationnels, les ressources mobilisées et le cadre de mise en oeuvre.",
            "- Capacité à analyser les résultats du projet et à proposer des ajustements crédibles.",
        ],
    ),
)


def _compact(value: str) -> str:
    return " ".join((value or "").replace("\n", " ").split())


def _heuristic_summary(sheet_raw: dict, rncp_raw: dict) -> str:
    base = (
        sheet_raw.get("objectifs")
        or rncp_raw.get("Activites visees :")
        or rncp_raw.get("Competences attestees :")
        or ""
    )
    return shorten(_compact(base), width=420, placeholder="...")


def _heuristic_job_summary(sheet_raw: dict, rncp_raw: dict) -> str:
    base = rncp_raw.get("Activites visees :") or sheet_raw.get("objectifs") or ""
    return shorten(_compact(base), width=520, placeholder="...")


def _heuristic_criteria(block: dict) -> str:
    haystack = _compact(" ".join([block.get("block", ""), block.get("skills_text", ""), *(block.get("items") or [])])).lower()
    for keywords, bullets in CRITERIA_RULES:
        if any(keyword in haystack for keyword in keywords):
            return "\n".join(bullets)

    items = [item for item in (block.get("items") or []) if item]
    if items:
        selected = items[:3]
        return "\n".join(f"- Maîtrise attendue sur {item[:1].lower() + item[1:]}" for item in selected)
    return "- Capacite a mobiliser les competences attendues dans un contexte professionnel."


def _extract_response_text(payload: dict) -> str:
    texts = []
    for item in payload.get("output", []):
        if item.get("type") != "message":
            continue
        for content in item.get("content", []):
            if content.get("type") == "output_text" and content.get("text"):
                texts.append(content["text"])
    return "\n".join(texts).strip()


def _generate_via_openai(sheet_raw: dict, rncp_raw: dict, evaluation_blocks: list[dict]) -> dict | None:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None

    model = os.getenv("OPENAI_MODEL", "gpt-4.1")
    prompt = f"""
Tu aides a preparer une fiche de formation premium en francais.

Retourne uniquement un JSON valide avec cette forme :
{{
  "summary": "resume premium en 2 ou 3 phrases",
  "job_summary": "reponse concise a la question : que fait le titulaire de la formation ?",
  "aptitudes": "liste courte d'aptitudes separees par -",
  "evaluation_blocks": [
    {{
      "block": "nom exact du bloc",
      "criteria": "criteres d'evaluation concis en puces texte"
    }}
  ]
}}

Contraintes :
- ne rien inventer hors du cadre fourni
- si une information manque, propose une formulation prudente
- garder un style clair, concis et professionnel
- conserver les noms de blocs existants tels quels

Donnees sheet:
{json.dumps(sheet_raw, ensure_ascii=False)}

Donnees RNCP:
{json.dumps(rncp_raw, ensure_ascii=False)}

Blocs evaluation actuels:
{json.dumps(evaluation_blocks, ensure_ascii=False)}
""".strip()

    response = requests.post(
        "https://api.openai.com/v1/responses",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "input": prompt,
        },
        timeout=90,
    )
    response.raise_for_status()
    text = _extract_response_text(response.json())
    if not text:
        return None

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
    return None


def generate_ai_drafts(source_data) -> dict:
    sheet_raw = source_data.sheet_raw or {}
    rncp_raw = source_data.rncp_raw or {}
    evaluation_blocks = source_data.evaluation_blocks or []

    generated = _generate_via_openai(sheet_raw, rncp_raw, evaluation_blocks)
    summary = (generated or {}).get("summary") or _heuristic_summary(sheet_raw, rncp_raw)
    job_summary = (generated or {}).get("job_summary") or _heuristic_job_summary(sheet_raw, rncp_raw)
    aptitudes = (generated or {}).get("aptitudes") or _derive_aptitudes(
        rncp_raw.get("Activites visees :"),
        sheet_raw.get("objectifs"),
        sheet_raw.get("competences"),
    )

    criteria_by_block = {
        item.get("block"): item.get("criteria", "")
        for item in (generated or {}).get("evaluation_blocks", [])
        if item.get("block")
    }

    next_blocks = []
    for block in evaluation_blocks:
        next_block = dict(block)
        ai_criteria = criteria_by_block.get(block.get("block"))
        if ai_criteria:
            next_block["criteria"] = ai_criteria
            next_block["criteria_origin"] = "ai"
        else:
            next_block["criteria"] = _heuristic_criteria(block)
            next_block["criteria_origin"] = "heuristic"
        next_blocks.append(next_block)

    source_data.ai_drafts = {
        **(source_data.ai_drafts or {}),
        "summary": summary,
        "job_summary": job_summary,
        "aptitudes": aptitudes,
    }
    source_data.evaluation_blocks = next_blocks
    source_data.save(update_fields=["ai_drafts", "evaluation_blocks", "updated_at"])

    return {
        "summary": summary,
        "job_summary": job_summary,
        "aptitudes": aptitudes,
        "evaluation_blocks": next_blocks,
        "used_openai": bool(generated),
    }
