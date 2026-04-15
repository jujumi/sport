from copy import deepcopy


def _index_blocks(page_definitions: dict | None) -> dict[tuple[str, str], dict]:
    indexed = {}
    for page in (page_definitions or {}).get("pages", []):
        page_key = str(page.get("number"))
        for block in page.get("blocks", []):
            indexed[(page_key, block.get("id"))] = block
    return indexed


def resolve_page_definitions(page_definitions: dict | None, default_layout: dict | None) -> list[dict]:
    if not default_layout:
        return deepcopy((page_definitions or {}).get("pages", []))

    pages = deepcopy((default_layout or {}).get("pages", []))
    existing = _index_blocks(page_definitions)

    for page in pages:
        page_key = str(page.get("number"))
        for block in page.get("blocks", []):
            current = existing.get((page_key, block.get("id")))
            if not current:
                continue
            for key in ("label", "x", "y", "w", "h"):
                if key in current:
                    block[key] = current[key]
    return pages


def merge_page_definitions(
    page_definitions: dict | None,
    layout_overrides: dict | None,
    default_layout: dict | None = None,
) -> list[dict]:
    pages = resolve_page_definitions(page_definitions, default_layout)
    overrides = layout_overrides or {}

    for page in pages:
        page_key = str(page.get("number"))
        page_overrides = overrides.get(page_key, {})
        for block in page.get("blocks", []):
            override = page_overrides.get(block.get("id"), {})
            for key in ("x", "y", "w", "h"):
                if key in override:
                    block[key] = override[key]

    return pages
