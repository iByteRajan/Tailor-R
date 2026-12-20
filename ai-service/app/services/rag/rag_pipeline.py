from typing import Dict, List

from app.services.rag.query_generator import (
    generate_retrieval_queries
)

from app.services.rag.retriever import (
    retrieve_multi_query,
    deduplicate_documents
)

from app.services.rag.context_builder import (
    build_retrieval_context
)


SECTIONS: List[str] = [
    "projects",
    "experience",
    "skills",
    "achievements",
    "education",
    "certifications",
    "codingProfiles",
]


DEFAULT_SECTION_QUERIES: Dict[str, str] = {
    "projects": "software engineering projects, technical implementations, and full-stack or backend applications",
    "experience": "professional work experience, software engineering roles, responsibilities, and impact",
    "skills": "technical skills, programming languages, frameworks, tools, databases, and technologies",
    "achievements": "technical achievements, competitive programming awards, hackathons, rankings, and honors",
    "education": "education, university degree, academic field of study, coursework, and GPA or CGPA",
    "certifications": "technical certifications, professional courses, credentials, and issuers",
    "codingProfiles": "competitive programming profiles, platform ratings, problems solved, and contest participation",
}


def _ensure_section_queries(retrieval_queries, job_analysis) -> None:
    """
    Guarantee every section has at least one non-empty retrieval query so
    sections unmentioned in the job description are still searched and ranked.
    """

    jd_parts: List[str] = []

    job_title = getattr(job_analysis, "job_title", None)
    if isinstance(job_title, str) and job_title.strip():
        jd_parts.append(job_title.strip())

    technologies = getattr(job_analysis, "technologies", []) or []
    clean_techs = [
        str(t).strip()
        for t in technologies[:6]
        if t and str(t).strip()
    ]
    if clean_techs:
        jd_parts.append(", ".join(clean_techs))

    jd_suffix = " ".join(jd_parts)

    for section in SECTIONS:
        raw_queries = getattr(retrieval_queries, section, []) or []
        cleaned = [
            q.strip()
            for q in raw_queries
            if isinstance(q, str) and q.strip()
        ]
        if not cleaned:
            fallback = f"{DEFAULT_SECTION_QUERIES[section]} {jd_suffix}".strip()
            cleaned = [fallback]

        setattr(retrieval_queries, section, cleaned)


def _compute_section_k(
    config: dict | None = None,
    master_resume: dict | None = None,
    default_k: int = 10
) -> Dict[str, int]:
    """
    Compute per-section retrieval depth so configured limits and master-resume
    counts are never truncated by a hardcoded k.
    """

    limits = (config or {}).get("limits", {}) if isinstance(config, dict) else {}
    section_k: Dict[str, int] = {}

    for section in SECTIONS:
        raw_limit = limits.get(section)
        limit_val = 0
        if raw_limit is not None:
            try:
                parsed = int(raw_limit)
                if parsed > 0:
                    limit_val = parsed
            except (TypeError, ValueError):
                pass

        master_count = 0
        if isinstance(master_resume, dict):
            raw_items = master_resume.get(section, [])
            if isinstance(raw_items, list):
                master_count = len(raw_items)

        section_k[section] = max(default_k, limit_val, master_count)

    return section_k


def run_resume_rag(
    job_analysis,
    user_id: str,
    resume_id: str,
    config: dict | None = None,
    master_resume: dict | None = None
):

    # =================================================
    # 1. Generate specialized search queries
    # =================================================

    retrieval_queries = (
        generate_retrieval_queries(
            job_analysis
        )
    )

    _ensure_section_queries(
        retrieval_queries=retrieval_queries,
        job_analysis=job_analysis
    )

    section_k = _compute_section_k(
        config=config,
        master_resume=master_resume,
        default_k=10
    )


    # =================================================
    # 2. Retrieve documents for each section
    # =================================================

    results = retrieve_multi_query(

        queries=
            retrieval_queries,

        user_id=
            user_id,

        resume_id=
            resume_id,

        k_per_query=10,

        section_k=section_k
    )


    # =================================================
    # 3. Deduplicate each section
    # =================================================

    for section in results:

        results[section] = (
            deduplicate_documents(
                results[section]
            )
        )


    # =================================================
    # 4. Convert into LLM-friendly context
    # =================================================

    context = (
        build_retrieval_context(
            results
        )
    )


    return {

        "queries":
            retrieval_queries.model_dump(),

        "context":
            context
    }