"""
Workflow state definitions and reducers for LangGraph orchestration.
"""
from typing import Annotated, Dict, List, Optional
from typing_extensions import TypedDict

from app.models.schemas import (
    BusinessIdeaRequest,
    MarketResearchOutput,
    CompetitorAnalysisOutput,
    FinancialFeasibilityOutput,
    RiskAssessmentOutput,
    StrategySWOTOutput,
    ValidationConsistencyOutput,
    ViabilityScores,
    SourceReference,
    AgentExecutionInfo,
    AgentStatus,
    BusinessAnalysisResponse,
)


def merge_agent_statuses(
    left: Optional[Dict[str, AgentExecutionInfo]],
    right: Optional[Dict[str, AgentExecutionInfo]]
) -> Dict[str, AgentExecutionInfo]:
    """
    Reducer that deterministically merges per-agent execution statuses
    from parallel specialist nodes into a consolidated dictionary.
    """
    merged: Dict[str, AgentExecutionInfo] = dict(left or {})
    if right:
        merged.update(right)
    return merged


def merge_sources(
    left: Optional[List[SourceReference]],
    right: Optional[List[SourceReference]]
) -> List[SourceReference]:
    """
    Reducer that accumulates source references from research nodes
    and deduplicates by normalized URL.
    """
    existing_urls = set()
    result: List[SourceReference] = []

    for src in (left or []):
        norm_url = src.url.strip().lower()
        if norm_url and norm_url not in existing_urls:
            existing_urls.add(norm_url)
            result.append(src)
        elif not norm_url:
            result.append(src)

    for src in (right or []):
        norm_url = src.url.strip().lower()
        if norm_url and norm_url not in existing_urls:
            existing_urls.add(norm_url)
            result.append(src)
        elif not norm_url:
            result.append(src)

    return result


def merge_warnings(
    left: Optional[List[str]],
    right: Optional[List[str]]
) -> List[str]:
    """
    Reducer that accumulates non-sensitive warning messages in order
    and removes duplicates.
    """
    seen = set()
    result: List[str] = []
    for w in (left or []) + (right or []):
        w_clean = w.strip()
        if w_clean and w_clean not in seen:
            seen.add(w_clean)
            result.append(w_clean)
    return result


def merge_quota_exhausted(
    left: Optional[bool],
    right: Optional[bool]
) -> bool:
    """
    Reducer that preserves quota exhaustion state across concurrent specialist nodes.
    If any parallel branch encounters quota exhaustion, the entire state recognizes it.
    """
    return bool(left or right)


class WorkflowState(TypedDict, total=False):
    """
    Typed graph state for the multi-agent workflow.

    State design principles:
      1. Single Authoritative Writer: Each specialist writes to its own dedicated key
         (e.g., market_research, competitor_analysis) preventing write conflicts.
      2. Parallel Reduction: Nodes that run concurrently update agent_statuses,
         sources, and warnings via deterministic reducers.
      3. Non-sensitive: Contains no API credentials, internal stack traces, or secrets.
    """
    # Submission Input & Identifiers
    business_idea: BusinessIdeaRequest
    execution_id: Optional[str]
    analysis_id: Optional[int]

    # Specialist Agent Outputs (Single Authoritative Writers)
    market_research: Optional[MarketResearchOutput]
    competitor_analysis: Optional[CompetitorAnalysisOutput]
    financial_feasibility: Optional[FinancialFeasibilityOutput]
    risk_assessment: Optional[RiskAssessmentOutput]

    # Synthesis & Validation Outputs (Single Authoritative Writers)
    strategy_swot: Optional[StrategySWOTOutput]
    validation: Optional[ValidationConsistencyOutput]

    # Deterministic Scoring & Assembly (Single Authoritative Writer)
    viability_scores: Optional[ViabilityScores]
    final_response: Optional[BusinessAnalysisResponse]

    # Parallel-Merged Collections (Using Reducers)
    agent_statuses: Annotated[Dict[str, AgentExecutionInfo], merge_agent_statuses]
    sources: Annotated[List[SourceReference], merge_sources]
    warnings: Annotated[List[str], merge_warnings]

    # Overall Workflow Management
    workflow_status: AgentStatus
    correction_attempts: int
    quota_exhausted: Annotated[bool, merge_quota_exhausted]
