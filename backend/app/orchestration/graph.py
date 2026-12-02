"""
LangGraph workflow orchestrator for AI-Powered Business Idea Validator.
Coordinates concurrent specialist agents (Market Research, Competitor Analysis,
Financial Feasibility, Risk Assessment), Strategy & SWOT synthesis, strategic business analysis,
deterministic validation with bounded single-pass correction, deterministic scoring,
and comprehensive report assembly.
"""
import time
import uuid
import logging
from typing import Optional

from langgraph.graph import StateGraph, START, END

from app.models.schemas import (
    BusinessIdeaRequest,
    BusinessAnalysisResponse,
    AgentExecutionInfo,
    ViabilityScores,
    StrategySWOTOutput,
    ValidationConsistencyOutput,
)
from app.orchestration.state import WorkflowState
from app.services.scoring import calculate_overall_score, derive_verdict
from app.services.agent import run_business_analysis
from app.services.research_service import (
    search_market_evidence,
    search_competitor_evidence,
)
from app.services.specialist_agents import (
    run_market_research_agent,
    run_competitor_analysis_agent,
    run_financial_feasibility_agent,
    run_risk_assessment_agent,
)
from app.services.strategy_agent import run_strategy_swot_agent
from app.services.validation_agent import (
    validate_analysis_consistency,
    reconcile_contradictions,
)
from app.services.gemini_limiter import (
    gemini_limiter,
    GeminiQuotaExceededError,
)

logger = logging.getLogger("uvicorn.error")


# ==============================================================================
# Graph Node Implementations
# ==============================================================================

async def initialize_node(state: WorkflowState) -> dict:
    """
    1. Initialize: Validates and initializes graph state for the business idea proposal.
    Sets request-scoped execution identifiers and baseline status tracking.
    """
    raw_idea = state.get("business_idea")
    if not raw_idea:
        raise ValueError("Missing 'business_idea' in graph input state.")

    if isinstance(raw_idea, dict):
        idea = BusinessIdeaRequest.model_validate(raw_idea)
    elif isinstance(raw_idea, BusinessIdeaRequest):
        idea = raw_idea
    else:
        raise TypeError(f"Expected BusinessIdeaRequest or dict, got {type(raw_idea).__name__}")

    execution_id = state.get("execution_id") or uuid.uuid4().hex[:12]

    logger.info(
        "Initializing LangGraph workflow [Exec: %s] for idea: '%s'",
        execution_id,
        idea.title,
    )

    init_status = AgentExecutionInfo(
        agent_name="business_analysis",
        status="running",
        message="Workflow initialized; dispatching specialist agents concurrently",
    )

    return {
        "business_idea": idea,
        "execution_id": execution_id,
        "workflow_status": "running",
        "agent_statuses": {"business_analysis": init_status},
        "quota_exhausted": False,
    }


async def market_research_node(state: WorkflowState) -> dict:
    """
    Specialist: Market research agent
    """
    idea = state["business_idea"]
    start_time = time.perf_counter()

    if state.get("quota_exhausted") or gemini_limiter.is_quota_exhausted():
        logger.warning("market_research_node skipped: Gemini quota limit reached.")
        fail_status = AgentExecutionInfo(
            agent_name="market_research",
            status="failed",
            message="Market research agent skipped; Gemini API quota limit reached",
            duration_seconds=0.0,
            error_summary="Gemini API quota exceeded; call skipped",
        )
        return {
            "agent_statuses": {"market_research": fail_status},
            "warnings": ["Market research agent skipped: Gemini API quota exceeded"],
            "quota_exhausted": True,
        }

    try:
        logger.info("Executing market_research_node for idea: '%s'", idea.title)
        # 1. Gather external evidence (runs concurrently when safe)
        sources = await search_market_evidence(idea.industry, idea.title, max_results=3)
        output = await run_market_research_agent(idea, search_sources=sources)
        elapsed = round(time.perf_counter() - start_time, 2)

        completion_status = AgentExecutionInfo(
            agent_name="market_research",
            status="completed",
            message=f"Market research agent completed",
            duration_seconds=elapsed,
        )

        return {
            "market_research": output,
            "agent_statuses": {"market_research": completion_status},
            "sources": output.sources or sources,
        }

    except Exception as exc:
        elapsed = round(time.perf_counter() - start_time, 2)
        err_msg = str(exc)
        is_quota = gemini_limiter.is_quota_error(exc)
        logger.warning(
            "market_research_node encountered an error for '%s' after %.2fs (is_quota=%s): %s",
            idea.title,
            elapsed,
            is_quota,
            err_msg[:120],
        )

        fail_status = AgentExecutionInfo(
            agent_name="market_research",
            status="failed",
            message="Market research agent failed; Gemini API quota limit reached" if is_quota else "Market research agent failed; continuing with remaining modules",
            duration_seconds=elapsed,
            error_summary="Gemini API quota exceeded" if is_quota else err_msg[:120],
        )

        return {
            "agent_statuses": {"market_research": fail_status},
            "warnings": [f"Market research agent failed: {'Gemini API quota exceeded' if is_quota else err_msg[:100]}"],
            "quota_exhausted": True if is_quota else bool(state.get("quota_exhausted")),
        }


async def competitor_analysis_node(state: WorkflowState) -> dict:
    """
    Specialist: Competitor analysis agent
    """
    idea = state["business_idea"]
    start_time = time.perf_counter()

    if state.get("quota_exhausted") or gemini_limiter.is_quota_exhausted():
        logger.warning("competitor_analysis_node skipped: Gemini quota limit reached.")
        fail_status = AgentExecutionInfo(
            agent_name="competitor_analysis",
            status="failed",
            message="Competitor analysis agent skipped; Gemini API quota limit reached",
            duration_seconds=0.0,
            error_summary="Gemini API quota exceeded; call skipped",
        )
        return {
            "agent_statuses": {"competitor_analysis": fail_status},
            "warnings": ["Competitor analysis agent skipped: Gemini API quota exceeded"],
            "quota_exhausted": True,
        }

    try:
        logger.info("Executing competitor_analysis_node for idea: '%s'", idea.title)
        # 1. Gather external evidence (runs concurrently when safe)
        sources = await search_competitor_evidence(idea.industry, idea.title, max_results=3)
        output = await run_competitor_analysis_agent(idea, search_sources=sources)
        elapsed = round(time.perf_counter() - start_time, 2)

        completion_status = AgentExecutionInfo(
            agent_name="competitor_analysis",
            status="completed",
            message=f"Competitor analysis agent completed",
            duration_seconds=elapsed,
        )

        return {
            "competitor_analysis": output,
            "agent_statuses": {"competitor_analysis": completion_status},
            "sources": output.sources or sources,
        }

    except Exception as exc:
        elapsed = round(time.perf_counter() - start_time, 2)
        err_msg = str(exc)
        is_quota = gemini_limiter.is_quota_error(exc)
        logger.warning(
            "competitor_analysis_node encountered an error for '%s' after %.2fs (is_quota=%s): %s",
            idea.title,
            elapsed,
            is_quota,
            err_msg[:120],
        )

        fail_status = AgentExecutionInfo(
            agent_name="competitor_analysis",
            status="failed",
            message="Competitor analysis agent failed; Gemini API quota limit reached" if is_quota else "Competitor analysis agent failed; continuing with remaining modules",
            duration_seconds=elapsed,
            error_summary="Gemini API quota exceeded" if is_quota else err_msg[:120],
        )

        return {
            "agent_statuses": {"competitor_analysis": fail_status},
            "warnings": [f"Competitor analysis agent failed: {'Gemini API quota exceeded' if is_quota else err_msg[:100]}"],
            "quota_exhausted": True if is_quota else bool(state.get("quota_exhausted")),
        }


async def financial_feasibility_node(state: WorkflowState) -> dict:
    """
    Specialist: Financial feasibility agent
    """
    idea = state["business_idea"]
    start_time = time.perf_counter()

    if state.get("quota_exhausted") or gemini_limiter.is_quota_exhausted():
        logger.warning("financial_feasibility_node skipped: Gemini quota limit reached.")
        fail_status = AgentExecutionInfo(
            agent_name="financial_feasibility",
            status="failed",
            message="Financial feasibility agent skipped; Gemini API quota limit reached",
            duration_seconds=0.0,
            error_summary="Gemini API quota exceeded; call skipped",
        )
        return {
            "agent_statuses": {"financial_feasibility": fail_status},
            "warnings": ["Financial feasibility agent skipped: Gemini API quota exceeded"],
            "quota_exhausted": True,
        }

    try:
        logger.info("Executing financial_feasibility_node for idea: '%s'", idea.title)
        output = await run_financial_feasibility_agent(idea)
        elapsed = round(time.perf_counter() - start_time, 2)

        completion_status = AgentExecutionInfo(
            agent_name="financial_feasibility",
            status="completed",
            message=f"Financial feasibility agent completed",
            duration_seconds=elapsed,
        )

        return {
            "financial_feasibility": output,
            "agent_statuses": {"financial_feasibility": completion_status},
            
        }

    except Exception as exc:
        elapsed = round(time.perf_counter() - start_time, 2)
        err_msg = str(exc)
        is_quota = gemini_limiter.is_quota_error(exc)
        logger.warning(
            "financial_feasibility_node encountered an error for '%s' after %.2fs (is_quota=%s): %s",
            idea.title,
            elapsed,
            is_quota,
            err_msg[:120],
        )

        fail_status = AgentExecutionInfo(
            agent_name="financial_feasibility",
            status="failed",
            message="Financial feasibility agent failed; Gemini API quota limit reached" if is_quota else "Financial feasibility agent failed; continuing with remaining modules",
            duration_seconds=elapsed,
            error_summary="Gemini API quota exceeded" if is_quota else err_msg[:120],
        )

        return {
            "agent_statuses": {"financial_feasibility": fail_status},
            "warnings": [f"Financial feasibility agent failed: {'Gemini API quota exceeded' if is_quota else err_msg[:100]}"],
            "quota_exhausted": True if is_quota else bool(state.get("quota_exhausted")),
        }


async def risk_assessment_node(state: WorkflowState) -> dict:
    """
    Specialist: Risk assessment agent
    """
    idea = state["business_idea"]
    start_time = time.perf_counter()

    if state.get("quota_exhausted") or gemini_limiter.is_quota_exhausted():
        logger.warning("risk_assessment_node skipped: Gemini quota limit reached.")
        fail_status = AgentExecutionInfo(
            agent_name="risk_assessment",
            status="failed",
            message="Risk assessment agent skipped; Gemini API quota limit reached",
            duration_seconds=0.0,
            error_summary="Gemini API quota exceeded; call skipped",
        )
        return {
            "agent_statuses": {"risk_assessment": fail_status},
            "warnings": ["Risk assessment agent skipped: Gemini API quota exceeded"],
            "quota_exhausted": True,
        }

    try:
        logger.info("Executing risk_assessment_node for idea: '%s'", idea.title)
        output = await run_risk_assessment_agent(idea)
        elapsed = round(time.perf_counter() - start_time, 2)

        completion_status = AgentExecutionInfo(
            agent_name="risk_assessment",
            status="completed",
            message=f"Risk assessment agent completed",
            duration_seconds=elapsed,
        )

        return {
            "risk_assessment": output,
            "agent_statuses": {"risk_assessment": completion_status},
            
        }

    except Exception as exc:
        elapsed = round(time.perf_counter() - start_time, 2)
        err_msg = str(exc)
        is_quota = gemini_limiter.is_quota_error(exc)
        logger.warning(
            "risk_assessment_node encountered an error for '%s' after %.2fs (is_quota=%s): %s",
            idea.title,
            elapsed,
            is_quota,
            err_msg[:120],
        )

        fail_status = AgentExecutionInfo(
            agent_name="risk_assessment",
            status="failed",
            message="Risk assessment agent failed; Gemini API quota limit reached" if is_quota else "Risk assessment agent failed; continuing with remaining modules",
            duration_seconds=elapsed,
            error_summary="Gemini API quota exceeded" if is_quota else err_msg[:120],
        )

        return {
            "agent_statuses": {"risk_assessment": fail_status},
            "warnings": [f"Risk assessment agent failed: {'Gemini API quota exceeded' if is_quota else err_msg[:100]}"],
            "quota_exhausted": True if is_quota else bool(state.get("quota_exhausted")),
        }


async def strategy_swot_node(state: WorkflowState) -> dict:
    """
    3. Strategy & SWOT Synthesis (Fan-in Join): Consumes outputs of the four specialists
    to produce a unified SWOT matrix, refined problem/solution, and strategic recommendations.
    Resilient to failure: logs error and preserves outputs from earlier stages.
    """
    idea = state["business_idea"]
    start_time = time.perf_counter()

    if state.get("quota_exhausted") or gemini_limiter.is_quota_exhausted():
        logger.warning("strategy_swot_node skipped: Gemini quota limit reached.")
        fail_status = AgentExecutionInfo(
            agent_name="strategy_swot",
            status="failed",
            message="Strategy & SWOT agent skipped; Gemini API quota limit reached",
            duration_seconds=0.0,
            error_summary="Gemini API quota exceeded; call skipped",
        )
        return {
            "agent_statuses": {"strategy_swot": fail_status},
            "warnings": ["Strategy & SWOT synthesis module skipped: Gemini API quota exceeded"],
            "quota_exhausted": True,
        }

    try:
        logger.info("Executing strategy_swot_node for idea: '%s'", idea.title)
        output = await run_strategy_swot_agent(
            idea=idea,
            market=state.get("market_research"),
            competitor=state.get("competitor_analysis"),
            financial=state.get("financial_feasibility"),
            risk=state.get("risk_assessment"),
        )
        elapsed = round(time.perf_counter() - start_time, 2)

        completion_status = AgentExecutionInfo(
            agent_name="strategy_swot",
            status="completed",
            message=f"Strategy & SWOT synthesized ({len(output.short_term_recommendations)} short-term recs)",
            duration_seconds=elapsed,
        )

        return {
            "strategy_swot": output,
            "agent_statuses": {"strategy_swot": completion_status},
        }

    except Exception as exc:
        elapsed = round(time.perf_counter() - start_time, 2)
        err_msg = str(exc)
        is_quota = gemini_limiter.is_quota_error(exc)
        logger.warning(
            "strategy_swot_node encountered an error for '%s' after %.2fs: %s",
            idea.title,
            elapsed,
            err_msg,
        )

        fail_status = AgentExecutionInfo(
            agent_name="strategy_swot",
            status="failed",
            message="Strategy & SWOT agent failed; Gemini API quota limit reached" if is_quota else "Strategy & SWOT agent failed; continuing with remaining modules",
            duration_seconds=elapsed,
            error_summary="Gemini API quota exceeded" if is_quota else err_msg[:120],
        )

        return {
            "agent_statuses": {"strategy_swot": fail_status},
            "warnings": [f"Strategy & SWOT synthesis module failed: {'Gemini API quota exceeded' if is_quota else err_msg[:100]}"],
            "quota_exhausted": True if is_quota else bool(state.get("quota_exhausted")),
        }


async def business_analysis_node(state: WorkflowState) -> dict:
    """
    4. Business Analysis: Executes the core business analysis agent.
    Runs after Strategy & SWOT, inheriting specialist and strategic findings.
    Core business analysis is required for validation; errors propagate authoritatively.
    """
    idea = state["business_idea"]
    start_time = time.perf_counter()

    if state.get("quota_exhausted") or gemini_limiter.is_quota_exhausted():
        logger.error("business_analysis_node aborted: Gemini API quota limit reached.")
        fail_status = AgentExecutionInfo(
            agent_name="business_analysis",
            status="failed",
            message="Business analysis execution failed; Gemini API quota limit reached",
            duration_seconds=0.0,
            error_summary="Gemini API quota exceeded",
        )
        raise GeminiQuotaExceededError(
            "Google Gemini API quota has been reached. Please wait a moment before trying again, or check your Gemini plan quota limits."
        )

    try:
        logger.info("Executing business_analysis_node for: '%s'", idea.title)
        analysis_resp: BusinessAnalysisResponse = await run_business_analysis(idea)
        elapsed = round(time.perf_counter() - start_time, 2)

        completion_status = AgentExecutionInfo(
            agent_name="business_analysis",
            status="completed",
            message="Business analysis completed successfully",
            duration_seconds=elapsed,
        )

        return {
            "final_response": analysis_resp,
            "viability_scores": analysis_resp.viability_scores,
            "agent_statuses": {"business_analysis": completion_status},
        }

    except Exception as exc:
        elapsed = round(time.perf_counter() - start_time, 2)
        err_msg = str(exc)
        is_quota = gemini_limiter.is_quota_error(exc)
        logger.error(
            "business_analysis_node failed for '%s' after %.2fs: %s",
            idea.title,
            elapsed,
            err_msg,
        )

        fail_status = AgentExecutionInfo(
            agent_name="business_analysis",
            status="failed",
            message="Business analysis execution failed; Gemini API quota limit reached" if is_quota else "Business analysis execution failed",
            duration_seconds=elapsed,
            error_summary="Gemini API quota exceeded" if is_quota else "Failed to communicate with AI model service",
        )

        if is_quota:
            raise GeminiQuotaExceededError(
                "Google Gemini API quota has been reached. Please wait a moment before trying again, or check your Gemini plan quota limits."
            ) from exc

        # Propagate error with status recorded
        raise exc


async def validation_node(state: WorkflowState) -> dict:
    """
    5. Validation & Consistency: Audits findings across specialists and strategy
    for contradictions, unsupported assertions, and budget/risk alignment.
    Combines deterministic Python checks with LLM semantic evaluation.
    """
    idea = state["business_idea"]
    start_time = time.perf_counter()

    try:
        logger.info("Executing validation_node for idea: '%s'", idea.title)
        output = await validate_analysis_consistency(
            idea=idea,
            market=state.get("market_research"),
            competitor=state.get("competitor_analysis"),
            financial=state.get("financial_feasibility"),
            risk=state.get("risk_assessment"),
            strategy=state.get("strategy_swot"),
            sources=state.get("sources"),
        )
        elapsed = round(time.perf_counter() - start_time, 2)

        total_issues = (
            len(output.contradictions_detected)
            + len(output.unsupported_claims)
            + len(output.missing_evidence_warnings)
        )
        completion_status = AgentExecutionInfo(
            agent_name="validation",
            status="completed",
            message=f"Validation completed: status='{output.status}' ({total_issues} issues/notes flagged)",
            duration_seconds=elapsed,
        )

        return {
            "validation": output,
            "agent_statuses": {"validation": completion_status},
        }

    except Exception as exc:
        elapsed = round(time.perf_counter() - start_time, 2)
        err_msg = str(exc)
        logger.warning(
            "validation_node encountered an error for '%s' after %.2fs: %s",
            idea.title,
            elapsed,
            err_msg,
        )

        fail_status = AgentExecutionInfo(
            agent_name="validation",
            status="failed",
            message="Validation agent failed; continuing to scoring",
            duration_seconds=elapsed,
            error_summary=err_msg[:120],
        )

        return {
            "agent_statuses": {"validation": fail_status},
            "warnings": [f"Validation & consistency module failed: {err_msg[:100]}"],
        }


def should_correct(state: WorkflowState) -> str:
    """
    Conditional edge evaluator: Checks if a bounded single-pass correction should be run.
    Guarantees at most 1 correction pass; prevents endless loops.
    """
    attempts = state.get("correction_attempts", 0)
    if attempts >= 1:
        return "continue"

    val = state.get("validation")
    if not val:
        return "continue"

    has_critical = any(
        i.severity == "critical"
        for i in (val.contradictions_detected + val.unsupported_claims)
    )
    if has_critical or val.status == "failed":
        return "correct"

    return "continue"


async def correction_node(state: WorkflowState) -> dict:
    """
    6. Bounded Single-Pass Correction: Reconciles critical contradictions safely,
    recording reconciliation notes while preserving user inputs strictly.
    """
    idea = state["business_idea"]
    strategy = state.get("strategy_swot")
    val = state.get("validation")

    logger.info("Executing correction_node (Attempt 1/1) for idea: '%s'", idea.title)

    if strategy and val:
        reconciled_strat, reconciled_val = reconcile_contradictions(
            idea=idea,
            strategy=strategy,
            validation_output=val,
        )
        return {
            "strategy_swot": reconciled_strat,
            "validation": reconciled_val,
            "correction_attempts": 1,
            "warnings": ["Applied bounded single-pass reconciliation for detected contradictions."],
        }

    return {"correction_attempts": 1}


async def scoring_node(state: WorkflowState) -> dict:
    """
    7. Scoring: Deterministically computes composite viability score and derives verdict.
    Strictly preserves the existing 6-dimension formula and verdict thresholds.
    """
    final_resp = state.get("final_response")
    if not final_resp or not final_resp.viability_scores:
        raise ValueError("Cannot perform scoring: missing viability_scores in final_response.")

    scores: ViabilityScores = final_resp.viability_scores

    comp_adv = (
        scores.competitive_advantage
        if scores.competitive_advantage is not None
        else (scores.competition or 0.0)
    )

    calc_overall_score = calculate_overall_score(
        market_potential=scores.market_potential,
        innovation=scores.innovation,
        competitive_advantage=comp_adv,
        financial_feasibility=scores.financial_feasibility,
        growth_potential=scores.growth_potential,
        risk_level=scores.risk_level,
    )

    calc_verdict = derive_verdict(calc_overall_score)

    # Overwrite scores and verdict deterministically
    scores.overall_score = calc_overall_score
    scores.competitive_advantage = comp_adv
    scores.competition = comp_adv
    final_resp.verdict = calc_verdict

    logger.info(
        "Scoring node computed deterministic overall_score=%.1f, verdict='%s'",
        calc_overall_score,
        calc_verdict,
    )

    return {
        "final_response": final_resp,
        "viability_scores": scores,
    }


async def finalize_node(state: WorkflowState) -> dict:
    """
    8. Finalize: Assembles final response structure, harmonizes SWOT & recommendations
    from Strategy agent, attaches validation summary, financial details, sources,
    and concluding execution statuses.
    """
    final_resp = state.get("final_response")
    if not final_resp:
        raise ValueError("Cannot finalize workflow: final_response is missing.")

    # 1. Harmonize SWOT matrix and strategic recommendations from Strategy agent
    strategy = state.get("strategy_swot")
    if strategy:
        if strategy.swot:
            final_resp.swot = strategy.swot
        if strategy.refined_problem:
            final_resp.business_analysis.problem = strategy.refined_problem
        if strategy.refined_solution:
            final_resp.business_analysis.proposed_solution = strategy.refined_solution
        if strategy.unique_value_proposition:
            final_resp.business_analysis.unique_value_proposition = strategy.unique_value_proposition
        if strategy.short_term_recommendations or strategy.medium_term_recommendations:
            recs = list(strategy.short_term_recommendations) + list(strategy.medium_term_recommendations)
            if strategy.future_enhancements:
                recs.extend([
                    f"Potential future enhancement: {fe}" if not fe.startswith("Potential future") else fe
                    for fe in strategy.future_enhancements
                ])
            if recs:
                final_resp.recommendations = recs

    # 2. Attach validation summary
    val_summary = state.get("validation")
    if val_summary:
        final_resp.validation_summary = val_summary

    # 3. Attach detailed financial feasibility assessment
    financial_details = state.get("financial_feasibility")
    if financial_details:
        final_resp.financial_details = financial_details

    # 4. Attach aggregated research sources
    sources = list(state.get("sources", []))
    if sources:
        final_resp.sources = sources

    # 5. Attach per-agent execution statuses
    statuses = dict(state.get("agent_statuses", {}))
    final_resp.agent_statuses = statuses

    # 6. Attach canonical currency
    curr = getattr(state.get("business_idea"), "currency", "INR") or (financial_details.currency if financial_details else "INR")
    final_resp.currency = curr

    logger.info(
        "Workflow finalized successfully [Exec: %s] with %d agent statuses, %d sources, validation='%s'",
        state.get("execution_id", "unknown"),
        len(statuses),
        len(sources),
        val_summary.status if val_summary else "none",
    )

    return {
        "final_response": final_resp,
        "workflow_status": "completed",
    }


# ==============================================================================
# Graph Construction & Compilation
# ==============================================================================

def create_workflow_graph() -> StateGraph:
    r"""
    Constructs the full LangGraph StateGraph with parallel specialist execution,
    strategy synthesis, validation audit, bounded correction, and scoring:
      START -> initialize
        |--> market_research ---------\
        |--> competitor_analysis -----\
        |--> financial_feasibility ---\
        |--> risk_assessment ---------\
                                      v
                                strategy_swot
                                      v
                              business_analysis
                                      v
                                 validation
                                   /    \
                     [has_critical]      [clean / attempts>=1]
                           /                  \
                     correction                \
                           \                  /
                            v                v
                                  scoring
                                     v
                                 finalize
                                     v
                                    END
    """
    workflow = StateGraph(WorkflowState)

    # 1. Register Nodes
    workflow.add_node("initialize", initialize_node)
    workflow.add_node("market_research", market_research_node)
    workflow.add_node("competitor_analysis", competitor_analysis_node)
    workflow.add_node("financial_feasibility", financial_feasibility_node)
    workflow.add_node("risk_assessment", risk_assessment_node)
    workflow.add_node("strategy_swot", strategy_swot_node)
    workflow.add_node("business_analysis", business_analysis_node)
    workflow.add_node("validation", validation_node)
    workflow.add_node("correction", correction_node)
    workflow.add_node("scoring", scoring_node)
    workflow.add_node("finalize", finalize_node)

    # 2. Sequential start to initialization
    workflow.add_edge(START, "initialize")

    # 3. Fan-out: initialize triggers the 4 specialist agents concurrently
    workflow.add_edge("initialize", "market_research")
    workflow.add_edge("initialize", "competitor_analysis")
    workflow.add_edge("initialize", "financial_feasibility")
    workflow.add_edge("initialize", "risk_assessment")

    # 4. Fan-in: All 4 specialists connect to strategy_swot
    workflow.add_edge("market_research", "strategy_swot")
    workflow.add_edge("competitor_analysis", "strategy_swot")
    workflow.add_edge("financial_feasibility", "strategy_swot")
    workflow.add_edge("risk_assessment", "strategy_swot")

    # 5. Strategic synthesis flows into business analysis and validation audit
    workflow.add_edge("strategy_swot", "business_analysis")
    workflow.add_edge("business_analysis", "validation")

    # 6. Bounded single-pass correction decision
    workflow.add_conditional_edges(
        "validation",
        should_correct,
        {
            "correct": "correction",
            "continue": "scoring",
        },
    )
    workflow.add_edge("correction", "scoring")

    # 7. Downstream deterministic scoring and finalization
    workflow.add_edge("scoring", "finalize")
    workflow.add_edge("finalize", END)

    return workflow


# Pre-compiled, reusable graph instance
compiled_workflow = create_workflow_graph().compile()


async def run_business_validation_graph(
    idea: BusinessIdeaRequest,
    analysis_id: Optional[int] = None,
) -> BusinessAnalysisResponse:
    """
    Coordinates end-to-end execution of the LangGraph multi-agent business validation workflow.
    Ensures fresh, isolated request-scoped state for each invocation.
    """
    initial_state: WorkflowState = {
        "business_idea": idea,
        "analysis_id": analysis_id,
        "agent_statuses": {},
        "sources": [],
        "warnings": [],
        "correction_attempts": 0,
        "workflow_status": "pending",
    }

    final_state = await compiled_workflow.ainvoke(initial_state)

    final_response = final_state.get("final_response")
    if not final_response:
        raise RuntimeError("LangGraph workflow completed without producing a valid BusinessAnalysisResponse.")

    return final_response
