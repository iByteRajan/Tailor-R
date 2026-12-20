from app.schemas.evidence import SelectedEvidence


SECTIONS = [
    "projects",
    "experience",
    "skills",
    "achievements",
    "education",
    "certifications",
    "codingProfiles",
]


def _parse_limit(section: str, value) -> int | None:
    if value is None:
        return None

    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid limit for '{section}': {value}"
        )

    if parsed < 0:
        raise ValueError(
            f"Limit for '{section}' cannot be negative"
        )

    return parsed


def validate_selected_evidence(
    selected: SelectedEvidence,
    evidence: dict,
    config: dict
) -> SelectedEvidence:

    sections_config = config.get("sections", {}) or {}
    limits_config = config.get("limits", {}) or {}

    for section in SECTIONS:

        # Respect section enable/disable strictly.
        enabled = sections_config.get(section, True)
        if not enabled:
            setattr(selected, section, [])
            continue

        # Parse numeric limit (None = no limit, 0 = include zero items).
        limit = _parse_limit(section, limits_config.get(section))
        if limit == 0:
            setattr(selected, section, [])
            continue

        # Build deduplicated available IDs preserving evidence order.
        available_ids_ordered = []
        seen_available = set()
        for item in evidence.get(section, []) or []:
            item_id = item.get("metadata", {}).get("item_id")
            if item_id and item_id not in seen_available:
                available_ids_ordered.append(item_id)
                seen_available.add(item_id)

        # Always keep all unlimited education entries in authored order.
        if section == "education" and limit is None:
            setattr(selected, section, available_ids_ordered)
            continue

        # Filter invalid IDs and deduplicate while preserving selector order.
        cleaned_ids = []
        seen_selected = set()
        for item_id in getattr(selected, section, []) or []:
            if item_id in seen_available and item_id not in seen_selected:
                cleaned_ids.append(item_id)
                seen_selected.add(item_id)

        # Backfill up to target count (min(limit, available) or all available).
        target_count = (
            min(limit, len(available_ids_ordered))
            if limit is not None
            else len(available_ids_ordered)
        )

        if len(cleaned_ids) < target_count:
            for item_id in available_ids_ordered:
                if item_id not in seen_selected:
                    cleaned_ids.append(item_id)
                    seen_selected.add(item_id)
                    if len(cleaned_ids) >= target_count:
                        break

        setattr(
            selected,
            section,
            cleaned_ids[:target_count]
        )

    return selected