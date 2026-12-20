from typing import Any, Dict, List

from langchain_core.documents import Document


SECTION_ID_PREFIXES: Dict[str, str] = {
    "experience": "experience",
    "projects": "project",
    "education": "education",
    "skills": "skills",
    "achievements": "achievement",
    "certifications": "certification",
    "codingProfiles": "codingProfile",
}


def _clean(value: Any) -> str:
    """
    Convert a value into a clean string.
    """

    if value is None:
        return ""

    if isinstance(value, list):
        return ", ".join(
            str(item).strip()
            for item in value
            if item is not None and str(item).strip()
        )

    return str(value).strip()


def _clean_list(value: Any) -> List[str]:
    """
    Convert a value (list or scalar) into a list of non-empty strings.
    """

    if value is None:
        return []

    raw_items = value if isinstance(value, list) else [value]

    return [
        str(item).strip()
        for item in raw_items
        if item is not None and str(item).strip()
    ]


def _get_id(item: Dict[str, Any]) -> str:
    """
    Extract MongoDB _id safely.
    """

    raw_id = item.get("_id")
    if raw_id is None:
        return ""

    return str(raw_id).strip()


def get_resume_item_id(
    section: str,
    item: Dict[str, Any],
    index: int
) -> str:
    """
    Return the canonical item_id for a resume item.
    Matches MongoDB _id when present, otherwise uses a deterministic
    section-prefixed index matching server/src/services/templateRenderer.js.
    """

    prefix = SECTION_ID_PREFIXES.get(section, section)
    return _get_id(item) or f"{prefix}-{index}"


def is_meaningful_section_item(
    section: str,
    item: Any
) -> bool:
    """
    Return True when a section entry contains at least one non-empty
    meaningful field. Prevents blank placeholder rows from consuming
    section slots or being indexed into Chroma.
    """

    if not isinstance(item, dict):
        return False

    if section == "experience":
        return bool(
            _clean(item.get("role"))
            or _clean(item.get("company"))
            or _clean_list(item.get("bullets"))
        )

    if section == "projects":
        technologies = item.get("technologies")
        if not technologies:
            technologies = item.get("techStack", [])
        return bool(
            _clean(item.get("name"))
            or _clean(item.get("description"))
            or _clean_list(technologies)
            or _clean_list(item.get("bullets"))
        )

    if section == "education":
        return bool(
            _clean(item.get("institution"))
            or _clean(item.get("degree"))
            or _clean(item.get("field"))
            or _clean(item.get("cgpa"))
            or _clean(item.get("description"))
        )

    if section == "skills":
        return bool(
            _clean(item.get("category"))
            or _clean_list(item.get("items"))
        )

    if section == "achievements":
        return bool(
            _clean(item.get("title"))
            or _clean(item.get("description"))
        )

    if section == "certifications":
        return bool(
            _clean(item.get("name"))
            or _clean(item.get("issuer"))
            or _clean(item.get("date"))
            or _clean(item.get("description"))
        )

    if section == "codingProfiles":
        return bool(
            _clean(item.get("platform"))
            or _clean(item.get("username"))
            or _clean(item.get("url"))
        )

    return False


def build_resume_documents(
    resume: Dict[str, Any],
    user_id: str,
    resume_id: str
) -> List[Document]:

    documents: List[Document] = []


    # =====================================================
    # SUMMARY
    # =====================================================

    summary = _clean(
        resume.get("summary")
    )

    if summary:

        documents.append(
            Document(

                page_content=(
                    f"Resume Summary:\n"
                    f"{summary}"
                ),

                metadata={
                    "user_id": user_id,
                    "resume_id": resume_id,
                    "section": "summary",
                    "item_id": "summary"
                }
            )
        )


    # =====================================================
    # EXPERIENCE
    # =====================================================

    experiences = resume.get(
        "experience",
        []
    )

    if isinstance(experiences, list):

        for index, experience in enumerate(
            experiences
        ):

            if not is_meaningful_section_item(
                "experience",
                experience
            ):
                continue


            role = _clean(
                experience.get("role")
            )

            company = _clean(
                experience.get("company")
            )

            location = _clean(
                experience.get("location")
            )

            bullets = _clean_list(
                experience.get("bullets", [])
            )


            content_parts: List[str] = []

            if role:
                content_parts.append(f"Role: {role}")

            if company:
                content_parts.append(f"Company: {company}")

            if location:
                content_parts.append(f"Location: {location}")

            if bullets:
                content_parts.append("Responsibilities:")
                content_parts.extend(bullets)


            content = "\n".join(content_parts)


            if not content.strip():
                continue


            item_id = get_resume_item_id(
                "experience",
                experience,
                index
            )


            documents.append(
                Document(

                    page_content=content,

                    metadata={
                        "user_id": user_id,
                        "resume_id": resume_id,
                        "section": "experience",
                        "item_id": item_id,
                        "role": role,
                        "company": company
                    }
                )
            )


    # =====================================================
    # PROJECTS
    # =====================================================

    projects = resume.get(
        "projects",
        []
    )

    if isinstance(projects, list):

        for index, project in enumerate(
            projects
        ):

            if not is_meaningful_section_item(
                "projects",
                project
            ):
                continue


            name = _clean(
                project.get("name")
            )

            description = _clean(
                project.get(
                    "description"
                )
            )

            raw_technologies = project.get("technologies")
            if not raw_technologies:
                raw_technologies = project.get("techStack", [])

            technologies = _clean_list(raw_technologies)

            bullets = _clean_list(
                project.get("bullets", [])
            )


            content_parts = []

            if name:
                content_parts.append(
                    f"Project: {name}"
                )


            if description:

                content_parts.append(
                    f"Description: {description}"
                )


            if technologies:

                content_parts.append(
                    "Technologies: "
                    + ", ".join(technologies)
                )


            if bullets:

                content_parts.append(
                    "Project Details:"
                )

                content_parts.extend(bullets)


            content = "\n".join(
                content_parts
            )


            if not content.strip():
                continue


            item_id = get_resume_item_id(
                "projects",
                project,
                index
            )


            documents.append(
                Document(

                    page_content=content,

                    metadata={
                        "user_id": user_id,
                        "resume_id": resume_id,
                        "section": "projects",
                        "item_id": item_id,
                        "name": name
                    }
                )
            )


    # =====================================================
    # EDUCATION
    # =====================================================

    education = resume.get(
        "education",
        []
    )

    if isinstance(education, list):

        for index, item in enumerate(
            education
        ):

            if not is_meaningful_section_item(
                "education",
                item
            ):
                continue


            institution = _clean(
                item.get("institution")
            )

            degree = _clean(
                item.get("degree")
            )

            field = _clean(
                item.get("field")
            )

            cgpa = _clean(
                item.get("cgpa")
            )

            description = _clean(
                item.get("description")
            )


            content_parts = []

            if institution:
                content_parts.append(f"Institution: {institution}")

            if degree:
                content_parts.append(f"Degree: {degree}")

            if field:
                content_parts.append(f"Field: {field}")

            if cgpa:
                content_parts.append(f"CGPA: {cgpa}")

            if description:
                content_parts.append(f"Description: {description}")


            content = "\n".join(content_parts)


            if not content.strip():
                continue


            item_id = get_resume_item_id(
                "education",
                item,
                index
            )


            documents.append(
                Document(

                    page_content=content,

                    metadata={
                        "user_id": user_id,
                        "resume_id": resume_id,
                        "section": "education",
                        "item_id": item_id
                    }
                )
            )


    # =====================================================
    # SKILLS
    # =====================================================

    skills = resume.get(
        "skills",
        []
    )

    if isinstance(skills, list):

        for index, skill_group in enumerate(
            skills
        ):

            if not is_meaningful_section_item(
                "skills",
                skill_group
            ):
                continue


            category = _clean(
                skill_group.get(
                    "category"
                )
            )

            items = _clean_list(
                skill_group.get("items", [])
            )


            content_parts = []

            if category:
                content_parts.append(f"Skill Category: {category}")

            if items:
                content_parts.append(f"Skills: {', '.join(items)}")


            content = "\n".join(content_parts)


            if not content.strip():
                continue


            item_id = get_resume_item_id(
                "skills",
                skill_group,
                index
            )


            documents.append(
                Document(

                    page_content=content,

                    metadata={
                        "user_id": user_id,
                        "resume_id": resume_id,
                        "section": "skills",
                        "item_id": item_id,
                        "category": category
                    }
                )
            )


    # =====================================================
    # ACHIEVEMENTS
    # =====================================================

    achievements = resume.get(
        "achievements",
        []
    )

    if isinstance(
        achievements,
        list
    ):

        for index, achievement in enumerate(
            achievements
        ):

            if not is_meaningful_section_item(
                "achievements",
                achievement
            ):
                continue


            title = _clean(
                achievement.get("title")
            )

            description = _clean(
                achievement.get(
                    "description"
                )
            )


            content_parts = []

            if title:
                content_parts.append(f"Achievement: {title}")

            if description:
                content_parts.append(description)


            content = "\n".join(content_parts)


            if not content.strip():
                continue


            item_id = get_resume_item_id(
                "achievements",
                achievement,
                index
            )


            documents.append(
                Document(

                    page_content=content,

                    metadata={
                        "user_id": user_id,
                        "resume_id": resume_id,
                        "section": "achievements",
                        "item_id": item_id
                    }
                )
            )

    # =====================================================
    # CERTIFICATIONS
    # =====================================================

    certifications = resume.get(
        "certifications",
        []
    )

    if isinstance(
        certifications,
        list
    ):

        for index, certification in enumerate(
            certifications
        ):

            if not is_meaningful_section_item(
                "certifications",
                certification
            ):
                continue


            name = _clean(
                certification.get("name")
            )

            issuer = _clean(
                certification.get("issuer")
            )

            date = _clean(
                certification.get("date")
            )

            description = _clean(
                certification.get("description")
            )


            content_parts = []

            if name:
                content_parts.append(f"Certification: {name}")

            if issuer:
                content_parts.append(f"Issuer: {issuer}")

            if date:
                content_parts.append(f"Date: {date}")

            if description:
                content_parts.append(f"Description: {description}")


            content = "\n".join(content_parts)


            if not content.strip():
                continue


            item_id = get_resume_item_id(
                "certifications",
                certification,
                index
            )


            documents.append(
                Document(

                    page_content=content,

                    metadata={
                        "user_id": user_id,
                        "resume_id": resume_id,
                        "section": "certifications",
                        "item_id": item_id
                    }
                )
            )

    # =====================================================
    # CODING PROFILES
    # =====================================================

    coding_profiles = resume.get(
        "codingProfiles",
        []
    )

    if isinstance(coding_profiles, list):

        for index, profile in enumerate(coding_profiles):

            if not is_meaningful_section_item(
                "codingProfiles",
                profile
            ):
                continue

            platform = _clean(profile.get("platform"))
            username = _clean(profile.get("username"))
            url = _clean(profile.get("url"))

            rating = _clean(profile.get("rating"))
            max_rating = _clean(profile.get("maxRating"))

            problems_solved = _clean(
                profile.get("problemsSolved")
            )

            contests_participated = _clean(
                profile.get("contestsParticipated")
            )

            content_parts = []

            if platform:
                content_parts.append(f"Coding Platform: {platform}")
            if username:
                content_parts.append(f"Username: {username}")
            if url:
                content_parts.append(f"Profile URL: {url}")
            if rating:
                content_parts.append(f"Current Rating: {rating}")
            if max_rating:
                content_parts.append(f"Maximum Rating: {max_rating}")
            if problems_solved:
                content_parts.append(f"Problems Solved: {problems_solved}")
            if contests_participated:
                content_parts.append(f"Contests Participated: {contests_participated}")

            content = "\n".join(content_parts)

            if not content.strip():
                continue

            item_id = get_resume_item_id(
                "codingProfiles",
                profile,
                index
            )

            documents.append(
                Document(
                    page_content=content,

                    metadata={
                        "user_id": user_id,
                        "resume_id": resume_id,
                        "section": "codingProfiles",
                        "item_id": item_id,
                        "platform": platform
                    }
                )
            )


    return documents