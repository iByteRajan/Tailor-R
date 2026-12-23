from typing import Any, Dict, List, Optional, Tuple

from app.schemas.tailored_resume import (
    TailoredAchievement,
    TailoredCertification,
    TailoredCodingProfile,
    TailoredEducation,
    TailoredExperience,
    TailoredProject,
    TailoredResume,
    TailoredSkills,
)

from app.services.rag.document_builder import (
    _clean,
    _clean_list,
    get_resume_item_id,
    is_meaningful_section_item,
)

from app.services.tailoring.instruction_overrides import (
    apply_instruction_overrides,
)


# Sections that can be controlled by the user.
CONTENT_SECTIONS = [
    "projects",
    "experience",
    "skills",
    "achievements",
    "education",
    "certifications",
    "codingProfiles",
]


# Sections for which a numeric limit is supported.
LIMITED_SECTIONS = [
    "projects",
    "experience",
    "achievements",
    "certifications",
    "codingProfiles",
]


def _normalize_text(value: Any) -> str:
    return " ".join(_clean(value).lower().split())


def _to_optional_int(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value) if value.is_integer() else int(round(value))
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = float(text)
        return int(parsed)
    except (TypeError, ValueError):
        return None


def _get_sections_config(
    config: dict
) -> dict:
    """
    Read section configuration.

    Missing section configuration defaults to True
    so older configurations remain compatible.
    """

    return config.get(
        "sections",
        {}
    ) or {}


def _get_limits_config(
    config: dict
) -> dict:
    """
    Read resume limits.

    Missing limits default to an empty dictionary.
    """

    return config.get(
        "limits",
        {}
    ) or {}


def _validate_limit(
    section: str,
    value
) -> int | None:
    """
    Validate a single numeric limit.

    None means:
        no limit

    0 means:
        include zero items

    Negative values are rejected because they are
    invalid resume configuration.
    """

    if value is None:
        return None

    try:
        value = int(value)
    except (TypeError, ValueError):
        raise ValueError(
            f"Invalid limit for '{section}': {value}"
        )

    if value < 0:
        raise ValueError(
            f"Limit for '{section}' cannot be negative"
        )

    return value


def _apply_limit(
    items: list,
    limit: int | None
) -> list:
    """
    Apply a deterministic limit.

    None -> no limit
    0    -> empty list
    n    -> first n items
    """

    if limit is None:
        return items

    return items[:limit]


def _build_master_lookup(
    master_resume: Optional[Dict[str, Any]]
) -> Dict[str, Dict[str, Dict[str, Any]]]:
    """
    Map section -> item_id -> raw master-resume dict using the exact same
    ID and non-empty rules as document_builder.build_resume_documents.
    """

    lookup: Dict[str, Dict[str, Dict[str, Any]]] = {
        section: {} for section in CONTENT_SECTIONS
    }

    if not isinstance(master_resume, dict):
        return lookup

    for section in CONTENT_SECTIONS:
        raw_items = master_resume.get(section, [])
        if not isinstance(raw_items, list):
            continue

        for index, item in enumerate(raw_items):
            if not is_meaningful_section_item(section, item):
                continue
            item_id = get_resume_item_id(section, item, index)
            if item_id and item_id not in lookup[section]:
                lookup[section][item_id] = item

    return lookup


def _identity_keys(section: str, data: Dict[str, Any]) -> List[Tuple[str, ...]]:
    """
    Return normalized identity keys (strongest first) used to recover
    LLM items whose `source_id` had a hex typo.
    """

    if section == "projects":
        name = _normalize_text(data.get("name"))
        return [(name,)] if name else []

    if section == "certifications":
        name = _normalize_text(data.get("name"))
        return [(name,)] if name else []

    if section == "experience":
        company = _normalize_text(data.get("company"))
        role = _normalize_text(data.get("role"))
        if company and role:
            return [(company, role)]
        return []

    if section == "education":
        institution = _normalize_text(data.get("institution"))
        degree = _normalize_text(data.get("degree"))
        field = _normalize_text(data.get("field"))
        keys: List[Tuple[str, ...]] = []
        if institution and degree and field:
            keys.append((institution, degree, field))
        if institution and degree:
            keys.append((institution, degree))
        return keys

    if section == "skills":
        category = _normalize_text(data.get("category"))
        return [(category,)] if category else []

    if section == "achievements":
        title = _normalize_text(data.get("title"))
        return [(title,)] if title else []

    if section == "codingProfiles":
        platform = _normalize_text(data.get("platform"))
        username = _normalize_text(data.get("username"))
        if platform and username:
            return [(platform, username)]
        return []

    return []


def _item_to_dict(item: Any) -> Dict[str, Any]:
    if hasattr(item, "model_dump"):
        return item.model_dump()
    if isinstance(item, dict):
        return item
    return {}


def _get_master_project_technologies(master_item: Dict[str, Any]) -> List[str]:
    raw_technologies = master_item.get("technologies")
    if not raw_technologies:
        raw_technologies = master_item.get("techStack", [])
    return _clean_list(raw_technologies)


def _protect_empty_subfields(
    section: str,
    item: Any,
    master_item: Optional[Dict[str, Any]]
) -> Any:
    """
    Prevent empty LLM defaults (e.g. [], "", None) from wiping out populated
    fields in the candidate's master resume.
    """

    if not master_item:
        return item

    if section == "projects":
        if not _clean(item.name) and _clean(master_item.get("name")):
            item.name = _clean(master_item.get("name"))
        master_techs = _get_master_project_technologies(master_item)
        if not _clean_list(item.technologies) and master_techs:
            item.technologies = master_techs
        master_bullets = _clean_list(master_item.get("bullets"))
        if not _clean_list(item.bullets) and master_bullets:
            item.bullets = master_bullets
        master_desc = _clean(master_item.get("description"))
        if not _clean(item.description) and master_desc:
            item.description = master_desc
        return item

    if section == "experience":
        if not _clean(item.role) and _clean(master_item.get("role")):
            item.role = _clean(master_item.get("role"))
        if not _clean(item.company) and _clean(master_item.get("company")):
            item.company = _clean(master_item.get("company"))
        master_location = _clean(master_item.get("location"))
        if not _clean(item.location) and master_location:
            item.location = master_location
        master_bullets = _clean_list(master_item.get("bullets"))
        if not _clean_list(item.bullets) and master_bullets:
            item.bullets = master_bullets
        return item

    if section == "skills":
        if not _clean(item.category) and _clean(master_item.get("category")):
            item.category = _clean(master_item.get("category"))
        master_items = _clean_list(master_item.get("items"))
        if not _clean_list(item.items) and master_items:
            item.items = master_items
        return item

    if section == "education":
        if not _clean(item.institution) and _clean(master_item.get("institution")):
            item.institution = _clean(master_item.get("institution"))
        if not _clean(item.degree) and _clean(master_item.get("degree")):
            item.degree = _clean(master_item.get("degree"))
        if not _clean(item.field) and _clean(master_item.get("field")):
            item.field = _clean(master_item.get("field"))
        if not _clean(item.cgpa) and _clean(master_item.get("cgpa")):
            item.cgpa = _clean(master_item.get("cgpa"))
        return item

    if section == "achievements":
        if not _clean(item.title) and _clean(master_item.get("title")):
            item.title = _clean(master_item.get("title"))
        master_desc = _clean(master_item.get("description"))
        if not _clean(item.description) and master_desc:
            item.description = master_desc
        return item

    if section == "certifications":
        if not _clean(item.name) and _clean(master_item.get("name")):
            item.name = _clean(master_item.get("name"))
        if not _clean(item.issuer) and _clean(master_item.get("issuer")):
            item.issuer = _clean(master_item.get("issuer"))
        if not _clean(item.date) and _clean(master_item.get("date")):
            item.date = _clean(master_item.get("date"))
        if not _clean(item.description) and _clean(master_item.get("description")):
            item.description = _clean(master_item.get("description"))
        return item

    if section == "codingProfiles":
        if not _clean(item.platform) and _clean(master_item.get("platform")):
            item.platform = _clean(master_item.get("platform"))
        if not _clean(item.username) and _clean(master_item.get("username")):
            item.username = _clean(master_item.get("username"))
        if not _clean(item.url) and _clean(master_item.get("url")):
            item.url = _clean(master_item.get("url"))
        if item.rating is None:
            item.rating = _to_optional_int(master_item.get("rating"))
        if item.maxRating is None:
            item.maxRating = _to_optional_int(master_item.get("maxRating"))
        if item.problemsSolved is None:
            item.problemsSolved = _to_optional_int(master_item.get("problemsSolved"))
        if item.contestsParticipated is None:
            item.contestsParticipated = _to_optional_int(
                master_item.get("contestsParticipated")
            )
        return item

    return item


def _parse_content_fields(content: str) -> Dict[str, Any]:
    """
    Parse structured key/value lines from a document_builder page_content
    string for fallback construction when master_resume is not provided.
    """

    parsed: Dict[str, Any] = {"_bullets": []}
    in_bullets = False

    for raw_line in (content or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line in ("Responsibilities:", "Project Details:"):
            in_bullets = True
            continue
        if ":" in line and not in_bullets:
            key, value = line.split(":", 1)
            parsed[key.strip().lower()] = value.strip()
        else:
            parsed["_bullets"].append(line)

    return parsed


def _build_fallback_item(
    section: str,
    item_id: str,
    master_item: Optional[Dict[str, Any]],
    evidence_item: Optional[Dict[str, Any]]
) -> Any:
    """
    Build a deterministic Tailored* model from the master resume (preferred)
    or selected evidence metadata/content when the LLM omitted a selected item.
    """

    if master_item:
        if section == "projects":
            return TailoredProject(
                source_id=item_id,
                name=_clean(master_item.get("name")),
                description=_clean(master_item.get("description")) or None,
                technologies=_get_master_project_technologies(master_item),
                bullets=_clean_list(master_item.get("bullets")),
            )
        if section == "experience":
            return TailoredExperience(
                source_id=item_id,
                role=_clean(master_item.get("role")),
                company=_clean(master_item.get("company")),
                location=_clean(master_item.get("location")) or None,
                bullets=_clean_list(master_item.get("bullets")),
            )
        if section == "skills":
            return TailoredSkills(
                source_id=item_id,
                category=_clean(master_item.get("category")),
                items=_clean_list(master_item.get("items")),
            )
        if section == "education":
            return TailoredEducation(
                source_id=item_id,
                institution=_clean(master_item.get("institution")),
                degree=_clean(master_item.get("degree")),
                field=_clean(master_item.get("field")) or None,
                cgpa=_clean(master_item.get("cgpa")) or None,
            )
        if section == "achievements":
            return TailoredAchievement(
                source_id=item_id,
                title=_clean(master_item.get("title")),
                description=_clean(master_item.get("description")) or None,
            )
        if section == "certifications":
            return TailoredCertification(
                source_id=item_id,
                name=_clean(master_item.get("name")),
                issuer=_clean(master_item.get("issuer")) or None,
                date=_clean(master_item.get("date")) or None,
                description=_clean(master_item.get("description")) or None,
            )
        if section == "codingProfiles":
            return TailoredCodingProfile(
                source_id=item_id,
                platform=_clean(master_item.get("platform")),
                username=_clean(master_item.get("username")),
                url=_clean(master_item.get("url")) or None,
                rating=_to_optional_int(master_item.get("rating")),
                maxRating=_to_optional_int(master_item.get("maxRating")),
                problemsSolved=_to_optional_int(master_item.get("problemsSolved")),
                contestsParticipated=_to_optional_int(
                    master_item.get("contestsParticipated")
                ),
            )

    metadata = (evidence_item or {}).get("metadata", {}) or {}
    parsed = _parse_content_fields((evidence_item or {}).get("content", ""))

    if section == "projects":
        tech_str = parsed.get("technologies", "")
        techs = [t.strip() for t in tech_str.split(",") if t.strip()]
        return TailoredProject(
            source_id=item_id,
            name=_clean(metadata.get("name")) or parsed.get("project", ""),
            description=parsed.get("description") or None,
            technologies=techs,
            bullets=parsed.get("_bullets", []),
        )
    if section == "experience":
        return TailoredExperience(
            source_id=item_id,
            role=_clean(metadata.get("role")) or parsed.get("role", ""),
            company=_clean(metadata.get("company")) or parsed.get("company", ""),
            location=parsed.get("location") or None,
            bullets=parsed.get("_bullets", []),
        )
    if section == "skills":
        skills_str = parsed.get("skills", "")
        items = [s.strip() for s in skills_str.split(",") if s.strip()]
        return TailoredSkills(
            source_id=item_id,
            category=_clean(metadata.get("category")) or parsed.get("skill category", ""),
            items=items,
        )
    if section == "education":
        return TailoredEducation(
            source_id=item_id,
            institution=parsed.get("institution", ""),
            degree=parsed.get("degree", ""),
            field=parsed.get("field") or None,
            cgpa=parsed.get("cgpa") or None,
        )
    if section == "achievements":
        return TailoredAchievement(
            source_id=item_id,
            title=parsed.get("achievement", ""),
            description=" ".join(parsed.get("_bullets", [])) or None,
        )
    if section == "certifications":
        return TailoredCertification(
            source_id=item_id,
            name=parsed.get("certification", ""),
            issuer=parsed.get("issuer") or None,
            date=parsed.get("date") or None,
            description=parsed.get("description") or None,
        )
    if section == "codingProfiles":
        return TailoredCodingProfile(
            source_id=item_id,
            platform=_clean(metadata.get("platform")) or parsed.get("coding platform", ""),
            username=parsed.get("username", ""),
            url=parsed.get("profile url") or None,
            rating=_to_optional_int(parsed.get("current rating")),
            maxRating=_to_optional_int(parsed.get("maximum rating")),
            problemsSolved=_to_optional_int(parsed.get("problems solved")),
            contestsParticipated=_to_optional_int(parsed.get("contests participated")),
        )

    return None


def _build_factual_summary_fallback(
    tailored: TailoredResume,
    master_resume: Optional[Dict[str, Any]]
) -> Optional[str]:
    """
    Generate a strictly factual summary when summary is enabled and the LLM
    returned null/empty. Never invents years of experience or unsupported skills.
    """

    if isinstance(master_resume, dict):
        original_summary = _clean(master_resume.get("summary"))
        if original_summary:
            return original_summary

    sentences: List[str] = []

    if tailored.experience:
        latest = tailored.experience[0]
        if latest.role and latest.company:
            sentences.append(f"{latest.role} with experience at {latest.company}.")
        elif latest.role:
            sentences.append(f"Experienced {latest.role}.")
    elif tailored.education:
        edu = tailored.education[0]
        if edu.degree and edu.field and edu.institution:
            sentences.append(
                f"{edu.degree} in {edu.field} student/graduate from {edu.institution}."
            )
        elif edu.degree and edu.institution:
            sentences.append(f"{edu.degree} from {edu.institution}.")
        elif edu.institution:
            sentences.append(f"Educated at {edu.institution}.")

    top_skills: List[str] = []
    seen_skills = set()
    for skill_group in tailored.skills:
        for skill in skill_group.items:
            cleaned = _clean(skill)
            if cleaned and cleaned.lower() not in seen_skills:
                top_skills.append(cleaned)
                seen_skills.add(cleaned.lower())
            if len(top_skills) >= 6:
                break
        if len(top_skills) >= 6:
            break

    if top_skills:
        sentences.append(
            f"Skilled in {', '.join(top_skills)}."
        )

    project_names = [
        _clean(project.name)
        for project in tailored.projects[:3]
        if _clean(project.name)
    ]
    if project_names:
        sentences.append(
            f"Built projects including {', '.join(project_names)}."
        )

    if not sentences:
        return None

    return " ".join(sentences)


def _reconcile_section(
    section: str,
    llm_items: List[Any],
    expected_ids: List[str],
    evidence_by_id: Dict[str, Dict[str, Any]],
    master_by_id: Dict[str, Dict[str, Any]],
    limit: Optional[int]
) -> List[Any]:

    if not expected_ids or limit == 0:
        return []

    expected_set = set(expected_ids)
    matched_by_id: Dict[str, Any] = {}
    matched_order: List[str] = []
    unmatched_llm_items: List[Any] = []

    # --------------------------------------------------
    # Pass 1: Exact source_id match + deduplication
    # --------------------------------------------------
    for item in llm_items or []:
        sid = _clean(getattr(item, "source_id", ""))
        if sid in expected_set and sid not in matched_by_id:
            item.source_id = sid
            matched_by_id[sid] = _protect_empty_subfields(
                section,
                item,
                master_by_id.get(sid)
            )
            matched_order.append(sid)
        elif sid not in expected_set:
            unmatched_llm_items.append(item)

    # --------------------------------------------------
    # Pass 2: Unique identity recovery for mangled IDs
    # --------------------------------------------------
    unmatched_expected_ids = [
        eid for eid in expected_ids if eid not in matched_by_id
    ]

    if unmatched_llm_items and unmatched_expected_ids and master_by_id:
        for item in unmatched_llm_items:
            if not unmatched_expected_ids:
                break

            item_keys = _identity_keys(section, _item_to_dict(item))
            recovered_id: Optional[str] = None

            for key in item_keys:
                candidates = [
                    eid
                    for eid in unmatched_expected_ids
                    if eid in master_by_id
                    and key in _identity_keys(section, master_by_id[eid])
                ]
                if len(candidates) == 1:
                    recovered_id = candidates[0]
                    break

            if recovered_id:
                item.source_id = recovered_id
                matched_by_id[recovered_id] = _protect_empty_subfields(
                    section,
                    item,
                    master_by_id.get(recovered_id)
                )
                matched_order.append(recovered_id)
                unmatched_expected_ids.remove(recovered_id)

    # --------------------------------------------------
    # Pass 3: Deterministic backfill for omitted items
    # --------------------------------------------------
    for eid in expected_ids:
        if eid in matched_by_id:
            continue
        fallback = _build_fallback_item(
            section=section,
            item_id=eid,
            master_item=master_by_id.get(eid),
            evidence_item=evidence_by_id.get(eid),
        )
        if fallback is not None:
            matched_by_id[eid] = fallback

    # --------------------------------------------------
    # Assemble final list preserving intended ordering
    # --------------------------------------------------
    final_items: List[Any] = []

    if section == "education":
        for eid in expected_ids:
            if eid in matched_by_id:
                final_items.append(matched_by_id[eid])
    else:
        used_ids = set()
        for sid in matched_order:
            if sid in matched_by_id and sid not in used_ids:
                final_items.append(matched_by_id[sid])
                used_ids.add(sid)
        for eid in expected_ids:
            if eid in matched_by_id and eid not in used_ids:
                final_items.append(matched_by_id[eid])
                used_ids.add(eid)

    return _apply_limit(final_items, limit)


def _apply_project_bullet_limit(
    projects: List[TailoredProject],
    bullet_limit: Optional[int]
) -> List[TailoredProject]:
    """
    Normalize project bullets and enforce the effective bullet limit
    (3 by default, overridden when custom instructions specify another count
    or None for all/varying bullets).
    """

    for project in projects:
        cleaned = _clean_list(project.bullets)
        if bullet_limit is not None:
            cleaned = cleaned[:bullet_limit]
        project.bullets = cleaned

    return projects


def validate_tailored_resume(
    tailored: TailoredResume,
    selected_evidence: dict,
    config: dict,
    master_resume: Optional[Dict[str, Any]] = None,
    override_meta: Optional[Dict[str, Any]] = None
) -> TailoredResume:

    # ==================================================
    # 1. READ CONFIGURATION, OVERRIDES & MASTER LOOKUP
    # ==================================================

    if override_meta is None:
        effective_config, override_meta = apply_instruction_overrides(config)
    else:
        effective_config = config or {}

    sections_config = _get_sections_config(
        effective_config
    )

    limits_config = _get_limits_config(
        effective_config
    )

    master_lookup = _build_master_lookup(
        master_resume
    )

    has_custom_instructions = bool(override_meta.get("has_custom_instructions"))
    explicitly_enabled = override_meta.get("explicitly_enabled", set())
    explicitly_disabled = override_meta.get("explicitly_disabled", set())
    overridden_limits = override_meta.get("overridden_limits", set())
    has_filtering_instruction = bool(override_meta.get("has_filtering_instruction"))
    project_bullet_limit = override_meta.get("project_bullets")

    # ==================================================
    # 2. RECONCILE EVERY SECTION AGAINST CONFIGURATION
    # ==================================================

    for section in CONTENT_SECTIONS:

        if section in explicitly_disabled:
            setattr(tailored, section, [])
            continue

        enabled = sections_config.get(
            section,
            True
        )

        evidence_items = (selected_evidence or {}).get(
            section,
            []
        ) or []

        if not enabled and not (has_custom_instructions and evidence_items):
            setattr(
                tailored,
                section,
                []
            )
            continue

        limit = (
            _validate_limit(
                section,
                limits_config.get(section)
            )
            if section in LIMITED_SECTIONS
            else None
        )

        if limit == 0:
            setattr(
                tailored,
                section,
                []
            )
            continue

        evidence_by_id: Dict[str, Dict[str, Any]] = {}
        expected_ids: List[str] = []

        for item in evidence_items:
            item_id = item.get("metadata", {}).get("item_id")
            if item_id and item_id not in evidence_by_id:
                evidence_by_id[item_id] = item
                expected_ids.append(item_id)

        if limit is not None:
            expected_ids = expected_ids[:limit]

        # When freeform filtering instructions exist (e.g. "Only include VoteSetu"),
        # keep LLM items without force-backfilling excluded ones from the section.
        llm_items = getattr(tailored, section, []) or []
        if (
            has_custom_instructions
            and has_filtering_instruction
            and section not in overridden_limits
            and section not in explicitly_enabled
            and llm_items
        ):
            filtered_items = []
            seen_ids = set()
            expected_set = set(expected_ids)
            master_by_id = master_lookup.get(section, {})
            for item in llm_items:
                sid = _clean(getattr(item, "source_id", ""))
                if sid in expected_set and sid not in seen_ids:
                    item.source_id = sid
                    filtered_items.append(
                        _protect_empty_subfields(section, item, master_by_id.get(sid))
                    )
                    seen_ids.add(sid)
            reconciled = _apply_limit(filtered_items, limit) if filtered_items else _reconcile_section(
                section=section,
                llm_items=llm_items,
                expected_ids=expected_ids,
                evidence_by_id=evidence_by_id,
                master_by_id=master_by_id,
                limit=limit,
            )
        else:
            reconciled = _reconcile_section(
                section=section,
                llm_items=llm_items,
                expected_ids=expected_ids,
                evidence_by_id=evidence_by_id,
                master_by_id=master_lookup.get(section, {}),
                limit=limit,
            )

        if section == "projects":
            reconciled = _apply_project_bullet_limit(
                reconciled,
                project_bullet_limit
            )

        setattr(
            tailored,
            section,
            reconciled
        )

    # ==================================================
    # 3. ENFORCE SUMMARY SECTION
    # ==================================================

    summary_enabled = sections_config.get("summary", True)
    has_llm_summary = bool(tailored.summary and tailored.summary.strip())

    if "summary" in explicitly_disabled:
        tailored.summary = None
    elif not summary_enabled:
        if not (has_custom_instructions and has_llm_summary):
            tailored.summary = None
    elif not has_llm_summary:
        if "summary" in explicitly_enabled or not (has_custom_instructions and has_filtering_instruction):
            tailored.summary = _build_factual_summary_fallback(
                tailored=tailored,
                master_resume=master_resume
            )

    # ==================================================
    # 4. FINAL SECTION SAFETY CHECK
    # ==================================================

    for section in CONTENT_SECTIONS:

        if section in explicitly_disabled:
            setattr(tailored, section, [])
            continue

        evidence_items = (selected_evidence or {}).get(section, []) or []
        if not sections_config.get(
            section,
            True
        ) and not (has_custom_instructions and evidence_items):
            setattr(
                tailored,
                section,
                []
            )

    if "summary" in explicitly_disabled:
        tailored.summary = None
    elif not sections_config.get("summary", True) and not (has_custom_instructions and tailored.summary and tailored.summary.strip()):
        tailored.summary = None

    # ==================================================
    # 5. RETURN FINAL RESUME
    # ==================================================

    return tailored