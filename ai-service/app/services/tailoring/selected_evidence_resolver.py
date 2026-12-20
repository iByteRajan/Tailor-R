from typing import Dict

from app.schemas.evidence import SelectedEvidence


def resolve_selected_evidence(
    selected: SelectedEvidence,
    evidence: Dict
) -> Dict:

    resolved = {}

    sections = [
        "projects",
        "experience",
        "skills",
        "achievements",
        "education",
        "certifications",
        "codingProfiles"
    ]

    for section in sections:

        items_by_id = {}
        for item in evidence.get(section, []) or []:
            item_id = item.get("metadata", {}).get("item_id")
            if item_id and item_id not in items_by_id:
                items_by_id[item_id] = item

        ordered_items = []
        seen_ids = set()

        for item_id in getattr(selected, section, []) or []:
            if item_id in items_by_id and item_id not in seen_ids:
                ordered_items.append(items_by_id[item_id])
                seen_ids.add(item_id)

        resolved[section] = ordered_items

    return resolved