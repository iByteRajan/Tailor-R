from app.schemas.evidence import SelectedEvidence
from app.services.tailoring.instruction_overrides import (
    apply_instruction_overrides
)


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
    config: dict,
    override_meta: dict | None = None
) -> SelectedEvidence:

    if override_meta is None:
        effective_config, override_meta = apply_instruction_overrides(config)
    else:
        effective_config = config or {}

    sections_config = effective_config.get("sections", {}) or {}
    limits_config = effective_config.get("limits", {}) or {}

    has_custom_instructions = bool(override_meta.get("has_custom_instructions"))
    explicitly_enabled = override_meta.get("explicitly_enabled", set())
    explicitly_disabled = override_meta.get("explicitly_disabled", set())
    overridden_limits = override_meta.get("overridden_limits", set())
    has_filtering_instruction = bool(override_meta.get("has_filtering_instruction"))

    for section in SECTIONS:

        # Explicit custom-instruction disablement always wins.
        if section in explicitly_disabled:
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

        # Filter invalid IDs and deduplicate while preserving selector order.
        cleaned_ids = []
        seen_selected = set()
        for item_id in getattr(selected, section, []) or []:
            if item_id in seen_available and item_id not in seen_selected:
                cleaned_ids.append(item_id)
                seen_selected.add(item_id)

        enabled = sections_config.get(section, True)

        if not enabled:
            # Allow LLM selection to override a disabled checkbox when a freeform
            # custom instruction exists (and didn't explicitly disable this section).
            if has_custom_instructions and cleaned_ids:
                if limit is not None:
                    cleaned_ids = cleaned_ids[:limit]
                setattr(selected, section, cleaned_ids)
            else:
                setattr(selected, section, [])
            continue

        # Respect freeform item-level filtering instructions without force-backfilling
        # items the user asked to exclude.
        if (
            has_custom_instructions
            and has_filtering_instruction
            and section not in overridden_limits
            and section not in explicitly_enabled
        ):
            if limit is not None:
                cleaned_ids = cleaned_ids[:limit]
            setattr(selected, section, cleaned_ids)
            continue

        # Always keep all unlimited education entries in authored order.
        if section == "education" and limit is None:
            setattr(selected, section, available_ids_ordered)
            continue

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