import logging

from app.services.tailoring.instruction_overrides import apply_instruction_overrides
from app.services.tailoring.jd_parser import parse_job_description
from app.services.rag.rag_pipeline import run_resume_rag
from app.services.tailoring.evidence import prepare_evidence
from app.services.tailoring.selection_pipeline import run_evidence_selection
from app.services.tailoring.selected_evidence_resolver import resolve_selected_evidence
from app.services.tailoring.resume_tailor import tailor_resume
from app.services.tailoring.tailored_resume_validator import validate_tailored_resume


logger = logging.getLogger("tailor_ai.pipeline")


def run_tailoring_pipeline(
    job_description,
    user_id,
    resume_id,
    config,
    master_resume
):

    # --------------------------------------------------
    # Convert Pydantic ResumeConfig → normal dict
    #
    # The downstream tailoring functions use config.get()
    # so they expect a dictionary.
    # --------------------------------------------------

    if hasattr(config, "model_dump"):
        config = config.model_dump()

    effective_config, override_meta = apply_instruction_overrides(config)


    # --------------------------------------------------
    # 1. Analyze Job Description
    # --------------------------------------------------

    job_analysis = parse_job_description(
        job_description
    )


    # --------------------------------------------------
    # 2. Retrieve relevant resume information
    # --------------------------------------------------

    rag_result = run_resume_rag(
        job_analysis=job_analysis,
        user_id=user_id,
        resume_id=resume_id,
        config=effective_config,
        master_resume=master_resume
    )


    # --------------------------------------------------
    # 3. Prepare evidence
    # --------------------------------------------------

    evidence = prepare_evidence(
        context=rag_result["context"],
        config=effective_config,
        master_resume=master_resume,
        user_id=user_id,
        resume_id=resume_id,
        override_meta=override_meta
    )


    # --------------------------------------------------
    # 4. Select the most relevant evidence
    # --------------------------------------------------

    selected_evidence = run_evidence_selection(
        job_analysis=job_analysis,
        evidence=evidence,
        config=effective_config,
        override_meta=override_meta
    )


    # --------------------------------------------------
    # 5. Resolve selected IDs → actual resume evidence
    # --------------------------------------------------

    resolved_evidence = resolve_selected_evidence(
        selected=selected_evidence,
        evidence=evidence
    )


    # --------------------------------------------------
    # 6. Generate tailored resume
    # --------------------------------------------------

    original_summary = (
        master_resume.get("summary")
        if isinstance(master_resume, dict)
        else None
    )

    tailored_resume = tailor_resume(
        job_analysis=job_analysis,
        selected_evidence=resolved_evidence,
        config=effective_config,
        original_summary=original_summary
    )


    # --------------------------------------------------
    # 7. Validate final LLM output
    # --------------------------------------------------

    tailored_resume = validate_tailored_resume(
        tailored=tailored_resume,
        selected_evidence=resolved_evidence,
        config=effective_config,
        master_resume=master_resume,
        override_meta=override_meta
    )

    logger.info(
        "[pipeline] user=%s resume=%s summary=%s projects=%d experience=%d skills=%d education=%d achievements=%d certifications=%d codingProfiles=%d",
        user_id,
        resume_id,
        "yes" if tailored_resume.summary else "no",
        len(tailored_resume.projects),
        len(tailored_resume.experience),
        len(tailored_resume.skills),
        len(tailored_resume.education),
        len(tailored_resume.achievements),
        len(tailored_resume.certifications),
        len(tailored_resume.codingProfiles),
    )

    return {
        "job_analysis": job_analysis,
        "retrieval_queries": rag_result["queries"],
        "retrieved_context": evidence,
        "selected_evidence": selected_evidence,
        "resolved_evidence": resolved_evidence,
        "tailored_resume": tailored_resume
    }