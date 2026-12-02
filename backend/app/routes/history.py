import logging
from typing import List
from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.db.session import get_db
from app.models.db_models import BusinessIdea, BusinessAnalysis
from app.models.schemas import HistoryItemResponse, SavedAnalysisDetailResponse, BusinessIdeaDetail

logger = logging.getLogger("uvicorn.error")

router = APIRouter(prefix="/api/history", tags=["Analysis History"])


@router.get(
    "",
    response_model=List[HistoryItemResponse],
    summary="Get List of Saved Analyses",
    description="Returns a list of saved business evaluations ordered by newest first, without large JSON payloads."
)
def get_analysis_history(db: Session = Depends(get_db)) -> List[HistoryItemResponse]:
    """Retrieve all previously evaluated business analyses ordered by newest first."""
    try:
        results = (
            db.query(BusinessAnalysis, BusinessIdea)
            .join(BusinessIdea, BusinessAnalysis.business_idea_id == BusinessIdea.id)
            .order_by(desc(BusinessAnalysis.created_at))
            .all()
        )

        history_items = []
        for analysis, idea in results:
            data = analysis.analysis_data or {}
            item_curr = data.get("currency") or (data.get("financial_details") or {}).get("currency") or "INR"
            history_items.append(
                HistoryItemResponse(
                    analysis_id=analysis.id,
                    business_idea_id=idea.id,
                    title=idea.title,
                    industry=idea.industry,
                    target_market=idea.target_market,
                    business_type=idea.business_type,
                    currency=item_curr,
                    overall_score=analysis.overall_score or 0.0,
                    verdict=analysis.verdict or "Evaluation Complete",
                    created_at=analysis.created_at
                )
            )
        return history_items

    except Exception as e:
        logger.error(f"Error fetching analysis history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve evaluation history from the database."
        )


@router.get(
    "/{analysis_id}",
    response_model=SavedAnalysisDetailResponse,
    summary="Get Complete Analysis by ID",
    description="Returns the complete evaluation results and parent idea metadata for a given analysis ID."
)
def get_analysis_by_id(analysis_id: int, db: Session = Depends(get_db)) -> SavedAnalysisDetailResponse:
    """Retrieve a full saved analysis report including all 7 evaluation dimensions."""
    try:
        analysis = (
            db.query(BusinessAnalysis)
            .filter(BusinessAnalysis.id == analysis_id)
            .first()
        )
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Business analysis with ID {analysis_id} was not found."
            )

        idea = (
            db.query(BusinessIdea)
            .filter(BusinessIdea.id == analysis.business_idea_id)
            .first()
        )

        data = analysis.analysis_data or {}
        item_curr = data.get("currency") or (data.get("financial_details") or {}).get("currency") or "INR"
        raw_scores = data.get("viability_scores") or {}

        # Parse and ensure viability_scores contains deterministic overall_score and competitive_advantage
        from app.models.schemas import ViabilityScores
        from app.services.scoring import calculate_overall_score, derive_verdict

        scores_obj = ViabilityScores.model_validate(raw_scores)
        if analysis.overall_score is not None:
            scores_obj.overall_score = analysis.overall_score
        else:
            comp_adv = scores_obj.competitive_advantage if scores_obj.competitive_advantage is not None else (scores_obj.competition or 0.0)
            scores_obj.overall_score = calculate_overall_score(
                scores_obj.market_potential,
                scores_obj.innovation,
                comp_adv,
                scores_obj.financial_feasibility,
                scores_obj.growth_potential,
                scores_obj.risk_level
            )

        verdict_val = analysis.verdict or derive_verdict(scores_obj.overall_score)

        idea_detail = None
        if idea:
            idea_detail = BusinessIdeaDetail(
                id=idea.id,
                title=idea.title,
                description=idea.description,
                industry=idea.industry,
                target_audience=idea.target_audience,
                target_market=idea.target_market,
                business_type=idea.business_type,
                estimated_budget=idea.estimated_budget,
                currency=item_curr,
                created_at=idea.created_at
            )

        return SavedAnalysisDetailResponse(
            analysis_id=analysis.id,
            business_idea_id=analysis.business_idea_id,
            business_analysis=data.get("business_analysis"),
            competitors=data.get("competitors", []),
            swot=data.get("swot"),
            risks=data.get("risks", []),
            viability_scores=scores_obj,
            verdict=verdict_val,
            currency=item_curr,
            recommendations=data.get("recommendations", []),
            sources=data.get("sources", []),
            agent_statuses=data.get("agent_statuses", {}),
            validation_summary=data.get("validation_summary"),
            financial_details=data.get("financial_details"),
            idea=idea_detail,
            created_at=analysis.created_at
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching analysis ID {analysis_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve analysis details from the database."
        )


@router.delete(
    "/{analysis_id}",
    summary="Delete an Analysis Record",
    description="Deletes the specified analysis and ensures no orphaned parent ideas remain."
)
def delete_analysis(analysis_id: int, db: Session = Depends(get_db)):
    """Deletes an analysis and cleanly removes the parent idea if no other analyses exist."""
    try:
        analysis = (
            db.query(BusinessAnalysis)
            .filter(BusinessAnalysis.id == analysis_id)
            .first()
        )
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Analysis with ID {analysis_id} not found."
            )

        idea_id = analysis.business_idea_id
        parent_idea = db.query(BusinessIdea).filter(BusinessIdea.id == idea_id).first()

        remaining_count = (
            db.query(BusinessAnalysis)
            .filter(
                BusinessAnalysis.business_idea_id == idea_id,
                BusinessAnalysis.id != analysis_id
            )
            .count()
        )

        if remaining_count == 0 and parent_idea:
            db.delete(parent_idea)
        else:
            db.delete(analysis)

        db.commit()
        logger.info(f"Deleted analysis ID {analysis_id} (parent idea cleaned up: {remaining_count == 0}).")
        return {
            "message": "Analysis deleted successfully",
            "analysis_id": analysis_id
        }

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"Error deleting analysis ID {analysis_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete analysis record."
        )
