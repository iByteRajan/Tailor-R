import json


def _format_evidence_for_prompt(evidence: dict) -> str:
    """
    Format candidate evidence for LLM prompts as clean JSON using only
    the exact `source_id` key expected in structured outputs, removing
    conflicting `user_id` and `resume_id` ObjectIds.
    """

    formatted = {}

    for section, items in (evidence or {}).items():
        formatted[section] = [
            {
                "source_id": item.get("metadata", {}).get("item_id"),
                "content": item.get("content", ""),
            }
            for item in (items or [])
            if item.get("metadata", {}).get("item_id")
        ]

    return json.dumps(formatted, indent=2)


def _format_config_for_prompt(config: dict) -> str:
    return json.dumps(config or {}, indent=2)


def build_jd_analysis_prompt(
    job_description: str
) -> str:

    return f"""
You are an expert technical recruiter and
job-description analyst.

Analyze the following job description.

Your job is NOT to write a resume.

Your job is to extract the information that will
later be used to tailor a candidate's resume.

JOB DESCRIPTION
---------------

{job_description}

---------------

Extract:

1. Job title
2. Seniority level
3. Required skills
4. Preferred skills
5. Responsibilities
6. Important keywords
7. Soft skills
8. Experience requirements
9. Education requirements
10. Technologies

IMPORTANT RULES:

- Only extract information actually present or
  strongly implied by the job description.

- Do not invent technologies.

- Do not add generic technologies just because
  they are common for this type of job.

- Preserve specific technology names such as:
  Node.js, Express.js, MongoDB, React.js,
  PostgreSQL, Docker, AWS, etc.

- Separate REQUIRED skills from PREFERRED skills.

- Responsibilities should represent what the
  candidate is expected to do.

- Keywords should include important ATS-relevant
  terms.

- Technologies should contain concrete tools,
  frameworks, languages, platforms, databases,
  libraries, and APIs.

Return the result according to the provided
structured schema.
"""




def build_tailoring_prompt(
    job_description: str,
    job_analysis,
    relevant_documents: list,
    config
) -> str:
    
    docs_text = "\n\n".join([
        f"Document {i+1}:\n{doc.page_content}"
        for i, doc in enumerate(relevant_documents)
    ])
    
    return f"""
You are an expert technical resume writer. Your task is to tailor a candidate's resume to a specific job description using the candidate's master resume data.

JOB DESCRIPTION
---------------
{job_description}
---------------

JOB ANALYSIS
---------------
{job_analysis}
---------------

CANDIDATE'S RESUME DATA (RETRIEVED)
---------------
{docs_text}
---------------

CONFIGURATION
---------------
{config}
---------------

RULES:
1. Tailor the resume to highlight the most relevant skills, experiences, and projects for the job description.
2. Ensure you strictly adhere to the provided schema for the output.
3. Do not invent or hallucinate any information. Only use the candidate's provided resume data.
4. Keep the descriptions concise and impactful, starting with strong action verbs.
5. If the configuration provides any specific instructions (like tone or length), follow them.

Return the result according to the provided structured schema.
"""


def build_retrieval_queries_prompt(
    job_analysis
) -> str:

    return f"""
You are an expert resume retrieval planner.

You are given a structured analysis of a job
description.

Your task is to create search queries that will
retrieve the most relevant evidence from a
candidate's master resume.

JOB ANALYSIS
------------

Job Title:
{job_analysis.job_title}

Seniority:
{job_analysis.seniority}

Required Skills:
{", ".join(job_analysis.required_skills)}

Preferred Skills:
{", ".join(job_analysis.preferred_skills)}

Responsibilities:
{", ".join(job_analysis.responsibilities)}

Keywords:
{", ".join(job_analysis.keywords)}

Technologies:
{", ".join(job_analysis.technologies)}

Soft Skills:
{", ".join(job_analysis.soft_skills)}

Experience Requirements:
{", ".join(job_analysis.experience_requirements)}

Education Requirements:
{", ".join(job_analysis.education_requirements)}

------------

Generate specialized semantic search queries
for these resume sections:

1. Projects
2. Experience
3. Skills
4. Achievements
5. Education
6. Certifications
7. Coding Profiles

RULES:

- Generate queries that describe the evidence
  we want to retrieve.

- Include relevant technologies, responsibilities,
  and keywords from the job where appropriate.

- Do not invent candidate experience.

- Do not assume that the candidate possesses
  a skill merely because the job requires it.

- Coding profile queries should target competitive
  programming platforms, programming ratings,
  maximum ratings, problem-solving activity,
  and contest participation.

- Do not assume that the candidate uses a particular
  coding platform.

- Certification queries should target certifications
  relevant to the job's skills and technologies.

- Generate at least ONE non-empty search query for ALL 7 sections
  (projects, experience, skills, achievements, education,
  certifications, codingProfiles), even if the job description does
  not explicitly mention requirements for that section.

- The queries are for retrieving candidate evidence,
  not generating resume content.

EXAMPLES:

Projects:
"projects demonstrating Node.js, Express.js,
MongoDB and REST API development"

Experience:
"experience involving backend development,
API development and database integration"

Skills:
"technical skills related to Node.js,
Express.js, MongoDB and JavaScript"

Achievements:
"achievements demonstrating programming,
backend development or technical problem solving"

Education:
"education relevant to computer science,
software engineering or information technology"

Certifications:
"certifications related to software development,
backend engineering and cloud technologies"

Coding Profiles:
"competitive programming profiles showing
platform ratings, problem-solving activity
and contest participation"

Return structured output according to the
provided schema.
"""



def build_evidence_selection_prompt(
    job_analysis,
    evidence,
    config
) -> str:

    return f"""
You are an expert resume relevance evaluator.

Your task is to rank and select candidate resume
items according to the user's configuration while
prioritizing relevance to the target job.

You MUST NOT rewrite the resume.

You MUST NOT create new information.

You can ONLY select items that appear in
the provided evidence.

JOB ANALYSIS
============

{job_analysis.model_dump_json(indent=2)}

CANDIDATE EVIDENCE
==================

{_format_evidence_for_prompt(evidence)}

USER CONFIGURATION
==================

{_format_config_for_prompt(config)}

CUSTOM USER INSTRUCTIONS
========================

{config.get("instructions", [])}

SELECTION RULES
===============

1. HIGHEST PRIORITY — CUSTOM USER INSTRUCTIONS:
   CUSTOM USER INSTRUCTIONS override ALL other configuration
   settings (`sections`, `limits`, `target_pages`) and ALL
   selection rules below. If a custom instruction asks to
   include a disabled section, exclude an enabled section,
   change an item count, or include/exclude specific items,
   ALWAYS follow the custom instruction first. Only ever copy
   real `source_id`s from CANDIDATE EVIDENCE.

2. Every selected ID MUST be copied verbatim from
   an item's `source_id` in CANDIDATE EVIDENCE.
   Never invent, modify, or duplicate a `source_id`.

3. Respect disabled sections (unless overridden by a custom instruction):
   If `sections.<section>` is `false` OR
   `limits.<section>` is `0`, return `[]` for
   that section.

4. Respect positive numeric limits (unless overridden by a custom instruction):
   If an enabled section has a positive integer
   limit `L` (for example, `limits.projects = 3`),
   rank all available items in that section from
   most relevant to least relevant to the target
   job (direct technical and responsibility
   alignment first, then general software
   engineering and problem-solving merit) and
   return `min(L, available_count)` UNIQUE
   `source_id`s in best-first order.
   NEVER return fewer than `min(L, available_count)`
   items.

5. Include all items for unlimited enabled sections (unless overridden by a custom instruction):
   If an enabled section has `null` / no numeric
   limit (including `education`, `skills`, and any
   other unlimited section), include ALL available
   `source_id`s from CANDIDATE EVIDENCE for that
   section, ordered from most relevant to least
   relevant (keep `education` in its original order).
   NEVER return an empty list for an enabled section
   that has evidence.

6. Prefer direct technical relevance when ranking,
   including technologies, responsibilities, or
   keywords matching the job description.

7. A project or achievement that demonstrates
   general software engineering, problem-solving,
   or UI/product execution should still be ranked
   and selected when needed to meet the configured
   section limit.

8. Do not rewrite any content.

9. Do not infer a technology from another
   technology.

For example:

MERN does NOT automatically prove that a
specific project used Node.js, Express.js,
or MongoDB unless those technologies are
explicitly present in the evidence.

Return only the structured selection.
"""


def build_resume_tailoring_prompt(
    job_analysis,
    selected_evidence,
    config,
    original_summary=None
) -> str:

    return f"""
You are an expert technical resume writer.

Your task is to create a tailored resume from
the candidate's existing resume evidence.

The target job is described by the job analysis.

You MUST follow all rules below.

JOB ANALYSIS
============

{job_analysis.model_dump_json(indent=2)}

ORIGINAL SUMMARY
===============

{original_summary or "No summary provided."}

SELECTED CANDIDATE EVIDENCE
===========================

{_format_evidence_for_prompt(selected_evidence)}

USER CONFIGURATION
==================

{_format_config_for_prompt(config)}

CUSTOM USER INSTRUCTIONS
========================

{config.get("instructions", [])}

CORE RULES
==========

1. HIGHEST PRIORITY — CUSTOM USER INSTRUCTIONS:
   CUSTOM USER INSTRUCTIONS override ALL other configuration
   settings (`sections`, `limits`, `project_bullets`, `target_pages`)
   and ALL default prompt rules below. Whenever a custom user
   instruction conflicts with any default rule (section inclusion,
   project count, number of key points/bullets per project, summary
   inclusion, tone, ordering, or length), ALWAYS follow the custom
   user instruction first. Still never fabricate facts not present
   in the candidate evidence.

2. Use ONLY information present in the
   selected candidate evidence and original
   summary.

   IMPORTANT: For the 'source_id' field in your
   output, copy each item's `source_id` verbatim
   from SELECTED CANDIDATE EVIDENCE.

3. COMPLETENESS INVARIANT (unless overridden by a custom instruction):
   Every item in SELECTED CANDIDATE EVIDENCE has
   already been selected and count-limited per
   the user's configuration. You MUST output
   EVERY item from every non-empty section of
   SELECTED CANDIDATE EVIDENCE (exact 1-to-1
   correspondence, with no duplicates).

4. NEVER drop, skip, or merge any selected project,
   education entry, experience, skill category,
   achievement, certification, or coding profile —
   even when `target_pages` is `1` (unless a custom
   user instruction asks you to). Satisfy
   `target_pages` by keeping bullet points concise
   and high-impact, NEVER by omitting selected
   items or enabled sections.

5. NEVER invent:

   - technologies
   - projects
   - companies
   - job titles
   - metrics
   - users
   - achievements
   - responsibilities
   - dates
   - certifications
   - coding profiles
   - employers
   - education details

6. You may rephrase existing information to make
   it clearer, stronger, more concise and more
   relevant to the target job.

7. Do not introduce a new factual claim while
   rewriting.

8. Preserve the original meaning.

9. Prefer terminology from the job description
   only when it accurately describes information
   already present in the candidate evidence.

10. Do NOT claim experience with a technology
    simply because the job description mentions it.

11. Do NOT infer one technology from another.

12. MERN does not automatically mean that a
    particular project used Node.js, Express.js,
    or MongoDB unless those technologies are
    explicitly present in the evidence.

13. Do not add sections disabled by the user
    (unless explicitly requested in CUSTOM USER INSTRUCTIONS).

14. Respect all section limits
    (unless overridden in CUSTOM USER INSTRUCTIONS).

SUMMARY
=======

If `sections.summary` is enabled (`true`):

- Write a concise 2-3 sentence professional summary
  whenever original summary OR any selected
  candidate evidence exists (do NOT return null).
- You may rewrite the original summary.
- You may combine facts supported by selected
  evidence.
- Keep it relevant to the target job.
- Do not invent years of experience.
- Do not introduce unsupported technologies.
- Only return null if `sections.summary` is `false`
  OR there is literally no candidate evidence at all.

You MUST NOT invent:
- technologies
- experience
- job titles
- companies
- achievements
- metrics
- responsibilities
- qualifications
- projects

Do not infer one technology from another.

For example:
"MERN" alone does not prove that a particular project used
Node.js, Express.js, or MongoDB unless those technologies are
explicitly present in the source evidence.

PROJECTS
========

Output EVERY selected project in SELECTED CANDIDATE EVIDENCE
(exact 1-to-1 match by `source_id`), unless a custom user
instruction explicitly specifies otherwise.

For each project:

- Preserve the original project identity.
- Preserve factual technologies.
- DEFAULT BULLET COUNT: Provide **3 concise, high-impact key points
  (`bullets`) per project by default**, selecting and refining the
  3 strongest factual points from the project's evidence (or all
  available factual points if fewer than 3 exist — never invent facts).
- OVERRIDE: If CUSTOM USER INSTRUCTIONS specifies a different number
  of key points/bullets (overall or per project), follow the custom
  instruction instead of the default of 3.
- Do not invent architecture, scale,
  performance numbers, users, or responsibilities.

EXPERIENCE
==========

Output EVERY selected experience entry in SELECTED CANDIDATE EVIDENCE.

Rewrite bullets to emphasize relevant
responsibilities while preserving factual meaning.

SKILLS
======

Output EVERY selected skill category in SELECTED CANDIDATE EVIDENCE.

Only use skills explicitly present in
selected candidate evidence.

You may reorder skills to prioritize
job-relevant technologies.

Do not add skills from the job description
that are absent from the candidate evidence.

ACHIEVEMENTS
============

Output EVERY selected achievement in SELECTED CANDIDATE EVIDENCE.

Do not invent metrics or accomplishments.

EDUCATION
=========

Output EVERY selected education entry in SELECTED CANDIDATE EVIDENCE.

Preserve the candidate's actual education data.

CERTIFICATIONS
==============

Output EVERY selected certification in SELECTED CANDIDATE EVIDENCE.

Preserve the actual certification name,
issuer, date, and description.

Do not invent certification information.

CODING PROFILES
===============

Output EVERY selected coding profile in SELECTED CANDIDATE EVIDENCE.

Preserve the actual platform, username,
url, rating, problems solved, and contests participated.

Do not invent coding profile information.

OUTPUT
======

Return only the structured TailoredResume object.
"""
