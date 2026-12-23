from typing import Dict, List

from app.services.rag.document_builder import (
    build_resume_documents
)

from app.services.tailoring.config_filter import (
    is_section_enabled
)


CONTENT_SECTIONS: List[str] = [
    "projects",
    "experience",
    "skills",
    "achievements",
    "education",
    "certifications",
    "codingProfiles",
]


def _dedupe_evidence_items(items: List[Dict]) -> List[Dict]:
    seen = set()
    unique: List[Dict] = []

    for item in items:
        item_id = item.get("metadata", {}).get("item_id")
        if not item_id or item_id in seen:
            continue
        seen.add(item_id)
        unique.append(item)

    return unique


def prepare_evidence(
    context: Dict,
    config: Dict,
    master_resume: Dict | None = None,
    user_id: str = "",
    resume_id: str = "",
    override_meta: Dict | None = None
) -> Dict:

    prepared: Dict[str, List[Dict]] = {}

    has_custom_instructions = bool(
        (override_meta or {}).get("has_custom_instructions")
        or [
            i for i in (config or {}).get("instructions", [])
            if isinstance(i, str) and i.strip()
        ]
    )
    explicitly_disabled = (override_meta or {}).get("explicitly_disabled", set())

    master_by_section: Dict[str, List[Dict]] = {
        section: [] for section in CONTENT_SECTIONS
    }

    if isinstance(master_resume, dict):
        master_docs = build_resume_documents(
            resume=master_resume,
            user_id=user_id,
            resume_id=resume_id
        )
        for doc in master_docs:
            section = doc.metadata.get("section")
            if section in master_by_section:
                master_by_section[section].append({
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                })

    for section in CONTENT_SECTIONS:

        if section in explicitly_disabled:
            prepared[section] = []
            continue

        # When freeform custom instructions exist, keep evidence available for
        # sections not explicitly disabled so instructions can override UI checkboxes.
        if not is_section_enabled(
            config,
            section
        ) and not has_custom_instructions:
            prepared[section] = []
            continue

        retrieved_items = _dedupe_evidence_items(
            context.get(section, [])
        )
        master_items = master_by_section.get(section, [])

        # Keep education strictly in the candidate's authored order while
        # ensuring every meaningful education item is present.
        if section == "education" and master_items:
            prepared[section] = _dedupe_evidence_items(master_items)
            continue

        # Preserve RAG semantic similarity order, then append any meaningful
        # master-resume items that retrieval missed.
        combined = list(retrieved_items)
        seen_ids = {
            item.get("metadata", {}).get("item_id")
            for item in combined
        }

        for master_item in master_items:
            item_id = master_item.get("metadata", {}).get("item_id")
            if item_id and item_id not in seen_ids:
                combined.append(master_item)
                seen_ids.add(item_id)

        prepared[section] = combined

    return prepared