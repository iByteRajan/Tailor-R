import copy
import re
from typing import Any, Dict, List, Optional, Set, Tuple


DEFAULT_PROJECT_BULLETS = 3


_NUMBER_WORDS: Dict[str, int] = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}

_NUMBER_TOKEN = r"(?:\d+|" + "|".join(_NUMBER_WORDS.keys()) + r")"

_SECTION_SYNONYMS: Dict[str, List[str]] = {
    "summary": [r"professional\s+summary", r"career\s+summary", r"summary"],
    "education": [r"education"],
    "experience": [r"work\s+experience", r"experience"],
    "projects": [r"projects?"],
    "skills": [r"technical\s+skills?", r"skills?"],
    "achievements": [r"achievements?"],
    "certifications": [r"certifications?"],
    "codingProfiles": [r"coding\s+profiles?", r"codingprofiles?"],
}

_LIMITED_SECTIONS: Set[str] = {
    "projects",
    "experience",
    "achievements",
    "certifications",
    "codingProfiles",
}

_NEGATION_VERB = (
    r"(?:do\s+not\s+include|don'?t\s+include|do\s+not\s+show|don'?t\s+show|"
    r"do\s+not\s+add|don'?t\s+add|omit|remove|exclude|skip|hide|drop|disable|"
    r"without|leave\s+out|no)"
)

_POSITIVE_VERB = (
    r"(?:always\s+include|must\s+include|definitely\s+include|include|keep|"
    r"add|show|enable|display|retain)"
)

_BULLET_NOUN = r"(?:key\s*points?|bullet\s*points?|bullets?|points?)"

_FILTERING_PATTERN = re.compile(
    r"\b(?:only\s+(?:include|keep|show|use|select)|exclude|remove|omit|skip|"
    r"drop|don'?t\s+include|do\s+not\s+include|without|instead\s+of)\b",
    re.IGNORECASE,
)


def _parse_number(token: str) -> Optional[int]:
    cleaned = token.strip().lower()
    if cleaned.isdigit():
        return int(cleaned)
    return _NUMBER_WORDS.get(cleaned)


def _parse_project_bullets_override(
    instructions: List[str]
) -> Tuple[bool, Optional[int]]:
    """
    Detect custom instructions controlling project key points / bullets.
    Returns (overridden, bullet_limit_or_None).
    """

    all_bullets_pattern = re.compile(
        rf"\b(?:all|every)\s+(?:of\s+the\s+)?{_BULLET_NOUN}\b|"
        rf"\bno\s+{_BULLET_NOUN}\s+limit\b|"
        rf"\bkeep\s+all\s+{_BULLET_NOUN}\b",
        re.IGNORECASE,
    )

    count_patterns = [
        # e.g. "Use 4 key points per project", "5 bullets for each project", "at most 2 bullets"
        re.compile(
            rf"\b(?:use|keep|include|have|limit(?:\s+to)?|at\s+most|up\s+to|max(?:imum)?(?:\s+of)?|exactly|only|write|give|show|add)?\s*"
            rf"(?P<num>{_NUMBER_TOKEN})\s+{_BULLET_NOUN}\b",
            re.IGNORECASE,
        ),
        # e.g. "limit project bullets to 4", "key points per project: 5"
        re.compile(
            rf"\b{_BULLET_NOUN}\s*(?:per\s+project|for\s+each\s+project|limit)?\s*(?:to|=|:|should\s+be|of)\s*(?P<num>{_NUMBER_TOKEN})\b",
            re.IGNORECASE,
        ),
    ]

    for line in instructions:
        if all_bullets_pattern.search(line):
            return True, None

    found_counts: List[int] = []

    for line in instructions:
        lowered = line.lower()
        # Ignore phrases like "3 years of experience" or "1 page" — patterns already require bullet noun.
        line_counts: List[int] = []
        for pattern in count_patterns:
            for match in pattern.finditer(lowered):
                num = _parse_number(match.group("num"))
                if num is not None and num >= 0:
                    line_counts.append(num)
        found_counts.extend(line_counts)

    if not found_counts:
        return False, None

    unique_counts = set(found_counts)
    # Multiple distinct counts across instructions (e.g. "4 bullets for VoteSetu, 2 for Typos")
    # means the LLM should follow those per-project instructions without a single hard cap.
    if len(unique_counts) > 1:
        return True, None

    return True, found_counts[-1]


def _parse_section_toggles(
    instructions: List[str],
    effective_sections: Dict[str, Any],
    explicitly_enabled: Set[str],
    explicitly_disabled: Set[str],
) -> None:
    """
    Detect explicit enable/disable directives for resume sections.
    """

    for line in instructions:
        # Split on clause separators ("and", ",", ";") carefully while checking full line too.
        clauses = re.split(r"(?:\s*[;,]\s*|\s+\band\b\s+|\s+\bbut\b\s+)", line, flags=re.IGNORECASE)
        for clause in clauses:
            stripped = clause.strip()
            if not stripped:
                continue

            for section, patterns in _SECTION_SYNONYMS.items():
                noun_group = "(?:" + "|".join(patterns) + ")"

                # Skip negation when part of "no <section> limit"
                if re.search(rf"\bno\s+{noun_group}\s+limit\b", stripped, re.IGNORECASE):
                    continue

                neg_match = re.search(
                    rf"\b{_NEGATION_VERB}\s+(?:the\s+|my\s+)?{noun_group}(?:\s+section)?\b",
                    stripped,
                    re.IGNORECASE,
                )
                if neg_match:
                    # Avoid treating "without omitting projects" or "no limit on projects" as disabling.
                    if re.search(rf"\bno\s+limit\s+on\s+(?:the\s+)?{noun_group}\b", stripped, re.IGNORECASE):
                        continue
                    effective_sections[section] = False
                    explicitly_disabled.add(section)
                    explicitly_enabled.discard(section)
                    continue

                pos_match = re.search(
                    rf"\b{_POSITIVE_VERB}\s+(?:the\s+|my\s+|all\s+(?:\w+\s+)?|only\s+)?{noun_group}(?:\s+section)?\b",
                    stripped,
                    re.IGNORECASE,
                )
                if pos_match:
                    # If the clause specifies "only 0 projects", let limit parsing handle disablement.
                    if re.search(rf"\b(?:0|zero)\s+{noun_group}\b", stripped, re.IGNORECASE):
                        continue
                    effective_sections[section] = True
                    explicitly_enabled.add(section)
                    explicitly_disabled.discard(section)


def _parse_section_limits(
    instructions: List[str],
    effective_sections: Dict[str, Any],
    effective_limits: Dict[str, Any],
    explicitly_enabled: Set[str],
    explicitly_disabled: Set[str],
    overridden_limits: Set[str],
) -> None:
    """
    Detect explicit numeric or unlimited overrides for limited sections
    (e.g. "Include all 3 projects", "Only 1 project", "Limit projects to 4").
    Carefully avoids confusing "4 key points per project" with project count.
    """

    for line in instructions:
        for section in _LIMITED_SECTIONS:
            noun_group = "(?:" + "|".join(_SECTION_SYNONYMS[section]) + ")"

            # 1. Unlimited directives: "all projects" (without a specific lower number after),
            #    "every project" (ONLY when NOT preceded by "for/per/in/on/to each/every"),
            #    "no projects limit", "no limit on projects"
            unlimited_match = re.search(
                rf"\bno\s+{noun_group}\s+limit\b|\bno\s+limit\s+on\s+(?:the\s+)?{noun_group}\b",
                line,
                re.IGNORECASE,
            )
            if unlimited_match:
                effective_limits[section] = None
                effective_sections[section] = True
                overridden_limits.add(section)
                explicitly_enabled.add(section)
                explicitly_disabled.discard(section)
                continue

            # "Include all 3 projects" -> explicit count of 3 (overrides UI limit of 2)
            all_with_num = re.search(
                rf"\ball\s+(?P<num>{_NUMBER_TOKEN})\s+{noun_group}\b",
                line,
                re.IGNORECASE,
            )
            if all_with_num:
                num = _parse_number(all_with_num.group("num"))
                if num is not None and num >= 0:
                    effective_limits[section] = num
                    overridden_limits.add(section)
                    if num == 0:
                        effective_sections[section] = False
                        explicitly_disabled.add(section)
                        explicitly_enabled.discard(section)
                    else:
                        effective_sections[section] = True
                        explicitly_enabled.add(section)
                        explicitly_disabled.discard(section)
                    continue

            # "Include all projects" / "keep all projects" -> remove numeric limit
            all_plain = re.search(
                rf"(?<!\bfor\s)(?<!\bper\s)(?<!\bin\s)(?<!\bon\s)(?<!\bto\s)\ball\s+(?:my\s+|the\s+)?{noun_group}\b",
                line,
                re.IGNORECASE,
            )
            if all_plain:
                effective_limits[section] = None
                effective_sections[section] = True
                overridden_limits.add(section)
                explicitly_enabled.add(section)
                explicitly_disabled.discard(section)
                continue

            # 2. Explicit count directives:
            #    "limit projects to 4", "projects limit: 4", "only 1 project",
            #    "include 3 projects", "at most 2 projects", "max 4 projects"
            limit_to_match = re.search(
                rf"\b(?:limit\s+{noun_group}\s+to|{noun_group}\s+limit\s*(?:to|:|=))\s*(?P<num>{_NUMBER_TOKEN})\b",
                line,
                re.IGNORECASE,
            )
            if limit_to_match:
                num = _parse_number(limit_to_match.group("num"))
                if num is not None and num >= 0:
                    effective_limits[section] = num
                    overridden_limits.add(section)
                    if num == 0:
                        effective_sections[section] = False
                        explicitly_disabled.add(section)
                        explicitly_enabled.discard(section)
                    else:
                        effective_sections[section] = True
                        explicitly_enabled.add(section)
                        explicitly_disabled.discard(section)
                    continue

            count_match = re.search(
                rf"\b(?:include|keep|show|select|only|use|at\s+most|up\s+to|max(?:imum)?(?:\s+of)?|exactly|just|top)\s+"
                rf"(?P<num>{_NUMBER_TOKEN})\s+{noun_group}\b",
                line,
                re.IGNORECASE,
            )
            if count_match:
                # Guard against "use 3 key points per project" (doesn't match here because
                # "key points per" sits between num and project, but double-check anyway).
                num = _parse_number(count_match.group("num"))
                if num is not None and num >= 0:
                    effective_limits[section] = num
                    overridden_limits.add(section)
                    if num == 0:
                        effective_sections[section] = False
                        explicitly_disabled.add(section)
                        explicitly_enabled.discard(section)
                    else:
                        effective_sections[section] = True
                        explicitly_enabled.add(section)
                        explicitly_disabled.discard(section)


def apply_instruction_overrides(
    config: Optional[Dict[str, Any]]
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Apply highest-priority custom user instructions on top of the UI config.
    Returns (effective_config, override_meta) without mutating the input config.
    """

    effective_config = copy.deepcopy(config) if isinstance(config, dict) else {}
    effective_sections = dict(effective_config.get("sections") or {})
    effective_limits = dict(effective_config.get("limits") or {})
    effective_config["sections"] = effective_sections
    effective_config["limits"] = effective_limits

    raw_instructions = effective_config.get("instructions") or []
    instructions = [
        str(item).strip()
        for item in raw_instructions
        if isinstance(item, str) and str(item).strip()
    ]
    effective_config["instructions"] = instructions

    raw_default_bullets = effective_limits.get("project_bullets")
    if raw_default_bullets is None:
        default_bullets: Optional[int] = DEFAULT_PROJECT_BULLETS
    else:
        try:
            parsed = int(raw_default_bullets)
            default_bullets = max(0, parsed)
        except (TypeError, ValueError):
            default_bullets = DEFAULT_PROJECT_BULLETS

    explicitly_enabled: Set[str] = set()
    explicitly_disabled: Set[str] = set()
    overridden_limits: Set[str] = set()

    bullets_overridden, bullet_override_val = _parse_project_bullets_override(instructions)
    project_bullets = bullet_override_val if bullets_overridden else default_bullets

    _parse_section_toggles(
        instructions=instructions,
        effective_sections=effective_sections,
        explicitly_enabled=explicitly_enabled,
        explicitly_disabled=explicitly_disabled,
    )

    _parse_section_limits(
        instructions=instructions,
        effective_sections=effective_sections,
        effective_limits=effective_limits,
        explicitly_enabled=explicitly_enabled,
        explicitly_disabled=explicitly_disabled,
        overridden_limits=overridden_limits,
    )

    has_filtering_instruction = any(
        _FILTERING_PATTERN.search(line) for line in instructions
    )

    effective_limits["project_bullets"] = project_bullets

    override_meta: Dict[str, Any] = {
        "has_custom_instructions": bool(instructions),
        "explicitly_enabled": explicitly_enabled,
        "explicitly_disabled": explicitly_disabled,
        "overridden_limits": overridden_limits,
        "project_bullets": project_bullets,
        "project_bullets_overridden": bullets_overridden,
        "has_filtering_instruction": has_filtering_instruction,
    }

    return effective_config, override_meta
