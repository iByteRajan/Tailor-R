import logging
import time

from fastapi import APIRouter, HTTPException

from app.schemas.request import TailoringRequest
from app.schemas.response import TailoringResponse, RAGResponse

from app.services.rag.document_builder import build_resume_documents
from app.services.rag.vector_store import index_resume

from app.services.tailoring.tailoring_pipeline import (
    run_tailoring_pipeline
)


logger = logging.getLogger("tailor_ai.tailoring")

router = APIRouter(
    prefix="/api/tailoring",
    tags=["Tailoring"]
)


@router.post("/generate", response_model=TailoringResponse)
async def generate_tailored_resume(request: TailoringRequest):

    started_at = time.perf_counter()
    logger.info("[tailoring] Start user=%s resume=%s", request.user_id, request.resume_id)

    try:

        # --------------------------------------------------
        # STEP 1: Build resume documents
        # --------------------------------------------------

        documents = build_resume_documents(
            resume=request.master_resume,
            user_id=request.user_id,
            resume_id=request.resume_id
        )

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="Master resume contains no usable information."
            )


        # --------------------------------------------------
        # STEP 2: Index resume
        # --------------------------------------------------

        index_resume(
            documents=documents,
            user_id=request.user_id,
            resume_id=request.resume_id
        )


        # --------------------------------------------------
        # STEP 3: Run tailoring pipeline
        # --------------------------------------------------

        result = run_tailoring_pipeline(
            job_description=request.job_description,
            user_id=request.user_id,
            resume_id=request.resume_id,
            config=request.config,
            master_resume=request.master_resume
        )


        # --------------------------------------------------
        # STEP 4: Build response
        # --------------------------------------------------

        response = TailoringResponse(
            tailored_resume=result["tailored_resume"],
            jd_analysis=result["job_analysis"].model_dump(),
            rag=RAGResponse(
                queries=result["retrieval_queries"],
                context=result["retrieved_context"]
            )
        )

        duration_ms = int((time.perf_counter() - started_at) * 1000)
        logger.info(
            "[tailoring] Done user=%s docs=%d duration=%dms",
            request.user_id,
            len(documents),
            duration_ms
        )

        return response


    except HTTPException:
        raise


    except Exception as error:

        logger.exception(
            "[tailoring] Error user=%s: %s",
            request.user_id,
            error
        )

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )