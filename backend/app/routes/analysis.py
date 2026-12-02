from fastapi import APIRouter, HTTPException, status, Depends
import logging
from sqlalchemy.orm import Session
from app.models.schemas import BusinessIdeaRequest, BusinessAnalysisResponse
from app.orchestration.graph import run_business_validation_graph
from app.services.gemini_limiter import GeminiQuotaExceededError
from app.db.session import get_db
from app.models.db_models import BusinessIdea, BusinessAnalysis

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/analysis", tags=["Business Analysis"])


@router.post(
    "/analyze",
    response_model=BusinessAnalysisResponse,
    status_code=status.HTTP_200_OK,
    summary="Validate and Analyze a Business Idea",
    description=(
        "Receives a business idea proposal, performs Pydantic validation, "
        "runs an AI-powered strategic analysis using PydanticAI and Google Gemini, "
        "and persists the idea and analysis results transactionally in PostgreSQL."
    ),
    responses={
        200: {
            "description": "Comprehensive business analysis completed and persisted successfully.",
            "model": BusinessAnalysisResponse,
        },
        422: {
            "description": "Validation error: Input data does not satisfy schema constraints.",
        },
        503: {
            "description": "Service unavailable: GEMINI_API_KEY is not configured.",
        },
        502: {
            "description": "Bad gateway: Upstream AI service error or network failure.",
        },
        500: {
            "description": "Internal server error: Database transaction failure.",
        },
    }
)
async def analyze_business_idea(
    request: BusinessIdeaRequest,
    db: Session = Depends(get_db)
) -> BusinessAnalysisResponse:
    """
    Endpoint that coordinates validation, AI execution, and transactional PostgreSQL persistence.
    """
    logger.info("Received analysis request for idea title: '%s' (Industry: %s)", request.title, request.industry)

    # 1. Run analysis through LangGraph workflow
    try:
        analysis_result = await run_business_validation_graph(request)
        logger.info("LangGraph business analysis completed successfully for: '%s'", request.title)
    except GeminiQuotaExceededError as q_err:
        logger.warning("Gemini quota exhausted during analysis for '%s': %s", request.title, str(q_err))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Google Gemini API rate limit or quota exceeded. The AI quota has been reached; please wait a moment before trying again, or check your Gemini provider limits."
        )
    except ValueError as val_err:
        err_msg = str(val_err)
        logger.warning("Configuration error in analysis endpoint: %s", err_msg)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=err_msg
        )
    except Exception as exc:
        raw_error = str(exc)
        logger.error(
            "Error executing AI business validation for '%s': %s",
            request.title,
            raw_error,
            exc_info=False
        )
        error_lower = raw_error.lower()
        if "quota" in error_lower or "429" in error_lower or "resource_exhausted" in error_lower:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Google Gemini API rate limit or quota exceeded. The AI quota has been reached; please wait a moment before trying again, or check your Gemini provider limits."
            )
        elif "api_key" in error_lower or "unauthenticated" in error_lower or "invalid_argument" in error_lower:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication failed with Google Gemini API. Please verify the GEMINI_API_KEY in backend/.env."
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="An error occurred while communicating with the AI service. Please verify your internet connection and API key."
            )

    # 2. Transactional Database Persistence
    # Only executed if AI generation and Pydantic validation succeeded
    try:
        from app.services.scoring import calculate_overall_score, derive_verdict

        # Deterministic single source of truth: compute overall score and verdict in backend
        scores = analysis_result.viability_scores
        comp_adv = scores.competitive_advantage if scores.competitive_advantage is not None else (scores.competition or 0.0)
        calc_score = calculate_overall_score(
            market_potential=scores.market_potential,
            innovation=scores.innovation,
            competitive_advantage=comp_adv,
            financial_feasibility=scores.financial_feasibility,
            growth_potential=scores.growth_potential,
            risk_level=scores.risk_level,
        )
        calc_verdict = derive_verdict(calc_score)

        # Enforce on response and in JSONB
        analysis_result.viability_scores.overall_score = calc_score
        analysis_result.viability_scores.competitive_advantage = comp_adv
        analysis_result.viability_scores.competition = comp_adv
        analysis_result.verdict = calc_verdict

        # Create and stage BusinessIdea record
        db_idea = BusinessIdea(
            title=request.title,
            description=request.description,
            industry=request.industry,
            target_audience=request.target_audience,
            target_market=request.target_market,
            business_type=request.business_type,
            estimated_budget=request.estimated_budget
        )
        db.add(db_idea)
        db.flush()  # Populates db_idea.id within transaction without committing yet

        # Serialize full AI result for JSONB storage (includes calculated overall_score and verdict)
        analysis_dict = analysis_result.model_dump(exclude={"analysis_id"})
        analysis_dict["currency"] = request.currency
        analysis_result.currency = request.currency
        analysis_dict["verdict"] = calc_verdict
        analysis_dict["viability_scores"]["overall_score"] = calc_score
        analysis_dict["viability_scores"]["competitive_advantage"] = comp_adv
        analysis_dict["viability_scores"]["competition"] = comp_adv

        # Create and stage BusinessAnalysis record linked to BusinessIdea
        db_analysis = BusinessAnalysis(
            business_idea_id=db_idea.id,
            verdict=calc_verdict,
            overall_score=calc_score,
            analysis_data=analysis_dict
        )
        db.add(db_analysis)

        # Commit both records atomically
        db.commit()
        db.refresh(db_analysis)

        # Attach database analysis_id to returned response
        analysis_result.analysis_id = db_analysis.id
        logger.info(
            "Persisted BusinessIdea (ID: %d) and BusinessAnalysis (ID: %d) in PostgreSQL.",
            db_idea.id,
            db_analysis.id
        )
        return analysis_result

    except Exception as db_err:
        db.rollback()
        logger.error(
            "Database transaction failed for '%s'. Rolled back changes. Error: %s",
            request.title,
            str(db_err)
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Business analysis succeeded, but saving the record to the database failed."
        )
