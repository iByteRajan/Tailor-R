from app.services.tailoring.jd_parser import parse_job_description
from app.services.rag.rag_pipeline import run_resume_rag
from app.services.tailoring.evidence import prepare_evidence
from app.services.tailoring.selection_pipeline import run_evidence_selection
from app.services.tailoring.selected_evidence_resolver import resolve_selected_evidence
from app.services.tailoring.resume_tailor import tailor_resume
from app.services.tailoring.tailored_resume_validator import validate_tailored_resume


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
        config=config,
        master_resume=master_resume
    )


    # --------------------------------------------------
    # 3. Prepare evidence
    # --------------------------------------------------

    evidence = prepare_evidence(
        context=rag_result["context"],
        config=config,
        master_resume=master_resume,
        user_id=user_id,
        resume_id=resume_id
    )


    # --------------------------------------------------
    # 4. Select the most relevant evidence
    # --------------------------------------------------

    selected_evidence = run_evidence_selection(
        job_analysis=job_analysis,
        evidence=evidence,
        config=config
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
        config=config,
        original_summary=original_summary
    )


    # --------------------------------------------------
    # 7. Validate final LLM output
    # --------------------------------------------------

    tailored_resume = validate_tailored_resume(
        tailored=tailored_resume,
        selected_evidence=resolved_evidence,
        config=config,
        master_resume=master_resume
    )

    print("\n========== RETRIEVED CONTEXT ==========")
    print(evidence)

    print("\n========== SELECTED EVIDENCE ==========")
    print(selected_evidence)

    print("\n========== RESOLVED EVIDENCE ==========")
    print(resolved_evidence)

    print("\n========== FINAL TAILORED RESUME ==========")
    print(tailored_resume)

    return {
        "job_analysis": job_analysis,
        "retrieval_queries": rag_result["queries"],
        "retrieved_context": evidence,
        "selected_evidence": selected_evidence,
        "resolved_evidence": resolved_evidence,
        "tailored_resume": tailored_resume
    }