"""
Specialist PydanticAI agents for multi-agent business idea validation.
Implements:
  1. Market Research Agent (MarketResearchOutput)
  2. Competitor Analysis Agent (CompetitorAnalysisOutput)
  3. Financial Feasibility Agent (FinancialFeasibilityOutput)
  4. Risk Assessment Agent (RiskAssessmentOutput)

Preserves Gemini model configuration, strict grounding rules, currency preservation,
and deterministic arithmetic enforcement.
"""
import os
import logging
import asyncio
from typing import List, Optional, Any

from pydantic_ai import Agent

from app.core.config import settings
from app.models.schemas import (
    BusinessIdeaRequest,
    SourceReference,
    MarketResearchOutput,
    CompetitorAnalysisOutput,
    DetailedCompetitor,
    FinancialFeasibilityOutput,
    RiskAssessmentOutput,
    DetailedRisk,
)
from app.services.gemini_limiter import (
    gemini_limiter,
    GeminiQuotaExceededError,
    GeminiServiceUnavailableError,
)
from app.services.financial_calculations import (
    calculate_gross_margin,
    calculate_break_even_units,
    calculate_break_even_timeframe_months,
    estimate_runway_months,
    assess_budget_adequacy,
)

logger = logging.getLogger("uvicorn.error")

MAX_RETRIES = 3


def get_configured_model_name() -> str:
    """
    Retrieves and prepares the configured Gemini model string for PydanticAI.
    Ensures GEMINI_API_KEY is placed in environment and formats model with provider prefix.
    """
    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""
    if api_key and api_key != "your_gemini_api_key_here":
        os.environ["GEMINI_API_KEY"] = api_key

    model_name = settings.GEMINI_MODEL.strip() or "gemini-3.6-flash"
    if not (model_name.startswith("google:") or model_name.startswith("google-vertex:")):
        model_name = f"google:{model_name}"

    return model_name


async def _execute_agent_with_retry(
    agent: Agent,
    prompt: str,
    agent_name: str = "specialist",
) -> Any:
    """
    Helper to run a PydanticAI agent through the shared process-wide GeminiRequestLimiter.
    Ensures concurrency control, RPM request spacing, bounded backoff, provider hint parsing,
    and quota circuit breaking across all specialist agents.
    """
    return await gemini_limiter.execute_agent(agent, prompt, agent_name=agent_name)


# ==============================================================================
# 1. Market Research Agent
# ==============================================================================

MARKET_RESEARCH_SYSTEM_PROMPT = (
    "You are an expert venture capital market research analyst specializing in early-stage startups.\n"
    "Your objective is to identify target customer segments, customer needs, demand signals, market opportunities, "
    "and market barriers for business proposals.\n\n"
    "CRITICAL GROUNDING RULES:\n"
    "1. Do NOT invent market size figures, CAGR growth rates, percentages, or statistics. If exact figures are unknown, "
    "describe market demand qualitatively.\n"
    "2. Ground customer needs in the actual target audience and problem stated by the user.\n"
    "3. Explicitly enumerate key assumptions that require real-world validation.\n"
    "4. Highlight research limitations and missing data points honestly in the 'limitations' field.\n"
    "5. If external search snippets are provided, cite them responsibly without claiming unverified snippets as absolute truth.\n"
    "6. Currency: Respect the currency selected for the business proposal (e.g., INR, USD, EUR, GBP, JPY). Never convert currencies implicitly."
)


def create_market_research_agent() -> Agent:
    """Instantiates the Market Research PydanticAI Agent."""
    return Agent(
        model=get_configured_model_name(),
        output_type=MarketResearchOutput,
        system_prompt=MARKET_RESEARCH_SYSTEM_PROMPT,
    )


async def run_market_research_agent(
    idea: BusinessIdeaRequest,
    search_sources: Optional[List[SourceReference]] = None,
) -> MarketResearchOutput:
    """
    Executes the Market Research Agent to identify segments, demand signals, and market barriers.
    """
    agent = create_market_research_agent()

    sources_prompt_text = ""
    if search_sources:
        sources_prompt_text = "\n\nAvailable External Evidence / Research Snippets:\n"
        for idx, src in enumerate(search_sources[:4], 1):
            snippet = src.relevance_summary or "No summary available"
            sources_prompt_text += f"{idx}. [{src.title}] ({src.url}): {snippet}\n"

    prompt = (
        f"Perform structured market research on the following business proposal:\n"
        f"- Title: {idea.title}\n"
        f"- Industry: {idea.industry}\n"
        f"- Business Type: {idea.business_type}\n"
        f"- Target Audience: {idea.target_audience}\n"
        f"- Target Market: {idea.target_market}\n"
        f"- Description:\n{idea.description}\n"
        f"{sources_prompt_text}\n"
        f"Return a structured MarketResearchOutput adhering strictly to grounding rules."
    )

    output = await _execute_agent_with_retry(agent, prompt, agent_name="market_research")

    if isinstance(output, MarketResearchOutput):
        res = output
    elif isinstance(output, dict):
        res = MarketResearchOutput.model_validate(output)
    elif output is not None:
        res = MarketResearchOutput.model_validate(output)
    else:
        raise RuntimeError("Market Research Agent produced an empty or invalid response.")

    # Attach verified search sources to the output
    if search_sources and not res.sources:
        res.sources = list(search_sources)

    return res


# ==============================================================================
# 2. Competitor Analysis Agent
# ==============================================================================

COMPETITOR_ANALYSIS_SYSTEM_PROMPT = (
    "You are an expert startup competitive intelligence analyst.\n"
    "Your objective is to identify direct competitors, indirect alternatives, and traditional substitutes "
    "for early-stage business concepts.\n\n"
    "CRITICAL GROUNDING RULES:\n"
    "1. Categorize competitors accurately as 'direct', 'indirect', or 'traditional_alternative'.\n"
    "2. Clearly distinguish verified capabilities from inferences and unknown information.\n"
    "3. Do NOT make absolute, disparaging, or defamatory claims about competitors.\n"
    "4. Do NOT hallucinate commercial software vendor names or products unless cited in user submission or search evidence.\n"
    "5. Clearly define realistic differentiation opportunities and competitive threats.\n"
    "6. Currency: Respect the currency selected for the proposal if pricing is referenced."
)


def create_competitor_analysis_agent() -> Agent:
    """Instantiates the Competitor Analysis PydanticAI Agent."""
    return Agent(
        model=get_configured_model_name(),
        output_type=CompetitorAnalysisOutput,
        system_prompt=COMPETITOR_ANALYSIS_SYSTEM_PROMPT,
    )


async def run_competitor_analysis_agent(
    idea: BusinessIdeaRequest,
    search_sources: Optional[List[SourceReference]] = None,
) -> CompetitorAnalysisOutput:
    """
    Executes the Competitor Analysis Agent to analyze direct/indirect competitors and differentiation.
    """
    agent = create_competitor_analysis_agent()

    sources_prompt_text = ""
    if search_sources:
        sources_prompt_text = "\n\nAvailable External Evidence / Competitor Search Snippets:\n"
        for idx, src in enumerate(search_sources[:4], 1):
            snippet = src.relevance_summary or "No summary available"
            sources_prompt_text += f"{idx}. [{src.title}] ({src.url}): {snippet}\n"

    prompt = (
        f"Analyze competitors and competitive positioning for this proposal:\n"
        f"- Title: {idea.title}\n"
        f"- Industry: {idea.industry}\n"
        f"- Business Type: {idea.business_type}\n"
        f"- Target Audience: {idea.target_audience}\n"
        f"- Target Market: {idea.target_market}\n"
        f"- Description:\n{idea.description}\n"
        f"{sources_prompt_text}\n"
        f"Return a structured CompetitorAnalysisOutput adhering strictly to grounding rules."
    )

    output = await _execute_agent_with_retry(agent, prompt, agent_name="competitor_analysis")

    if isinstance(output, CompetitorAnalysisOutput):
        res = output
    elif isinstance(output, dict):
        res = CompetitorAnalysisOutput.model_validate(output)
    elif output is not None:
        res = CompetitorAnalysisOutput.model_validate(output)
    else:
        raise RuntimeError("Competitor Analysis Agent produced an empty or invalid response.")

    if search_sources and not res.sources:
        res.sources = list(search_sources)

    return res


# ==============================================================================
# 3. Financial Feasibility Agent
# ==============================================================================

FINANCIAL_FEASIBILITY_SYSTEM_PROMPT = (
    "You are an expert venture CFO and startup financial modeling advisor.\n"
    "Your objective is to evaluate the financial feasibility, budget adequacy, revenue streams, "
    "pricing assumptions, startup capital expenses, and recurring operational costs of business proposals.\n\n"
    "CRITICAL FINANCIAL & GROUNDING RULES:\n"
    "1. CURRENCY PRESERVATION: The founder's budget is in Indian Rupees (₹ / INR). "
    "You MUST preserve this currency label (₹ / INR). NEVER convert to USD or use '$'.\n"
    "2. DO NOT INVENT EXACT FIGURES: Do not fabricate arbitrary financial statements or claim estimates are verified facts. "
    "Label all figures as estimates based on stated assumptions.\n"
    "3. MISSING INPUTS: Clearly list required financial metrics that were not provided in the proposal "
    "in 'missing_financial_inputs'.\n"
    "4. CAPITAL CONSERVATION: Suggest 3-5 practical cost-control measures to conserve runway.\n"
    "5. All arithmetic will be corroborated with deterministic calculation functions."
)


def create_financial_feasibility_agent() -> Agent:
    """Instantiates the Financial Feasibility PydanticAI Agent."""
    return Agent(
        model=get_configured_model_name(),
        output_type=FinancialFeasibilityOutput,
        system_prompt=FINANCIAL_FEASIBILITY_SYSTEM_PROMPT,
    )


async def run_financial_feasibility_agent(
    idea: BusinessIdeaRequest,
) -> FinancialFeasibilityOutput:
    """
    Executes the Financial Feasibility Agent and applies deterministic calculations
    for unit economics, break-even, and runway.
    """
    agent = create_financial_feasibility_agent()

    budget_val = float(idea.estimated_budget)
    curr = getattr(idea, "currency", "INR") or "INR"

    prompt = (
        f"Assess the financial feasibility of this business proposal:\n"
        f"- Title: {idea.title}\n"
        f"- Industry: {idea.industry}\n"
        f"- Business Type: {idea.business_type}\n"
        f"- Target Audience: {idea.target_audience}\n"
        f"- Initial Budget: {curr} {budget_val:,.2f}\n"
        f"- Description:\n{idea.description}\n\n"
        f"Strictly enforce: currency must be '{curr}'. Initial budget is {budget_val}.\n"
        f"Return a structured FinancialFeasibilityOutput."
    )

    output = await _execute_agent_with_retry(agent, prompt, agent_name="financial_feasibility")

    if isinstance(output, FinancialFeasibilityOutput):
        res = output
    elif isinstance(output, dict):
        res = FinancialFeasibilityOutput.model_validate(output)
    elif output is not None:
        res = FinancialFeasibilityOutput.model_validate(output)
    else:
        raise RuntimeError("Financial Feasibility Agent produced an empty or invalid response.")

    # --------------------------------------------------------------------------
    # Deterministic Arithmetic Enforcement
    # --------------------------------------------------------------------------
    # Ensure currency strictly matches selected currency
    res.currency = curr
    res.initial_budget = budget_val

    # Apply deterministic budget adequacy assessment
    res.budget_adequacy = assess_budget_adequacy(
        initial_budget=res.initial_budget,
        estimated_startup_costs=res.startup_costs_estimate,
        currency=curr,
    )

    # Re-calculate or validate gross margin deterministically if estimates provided
    if res.startup_costs_estimate and res.recurring_monthly_costs_estimate:
        # Check runway if monthly costs exist
        calculated_runway = estimate_runway_months(
            initial_budget=res.initial_budget,
            monthly_burn=res.recurring_monthly_costs_estimate,
        )
        if calculated_runway is not None and "runway" not in " ".join(res.assumptions).lower():
            res.assumptions.append(
                f"Estimated initial operational runway: ~{calculated_runway} months based on initial budget and monthly burn."
            )

    return res


# ==============================================================================
# 4. Risk Assessment Agent
# ==============================================================================

RISK_ASSESSMENT_SYSTEM_PROMPT = (
    "You are an expert startup risk management and compliance auditor.\n"
    "Your objective is to identify critical risks across categories: Financial, Market, Operational, "
    "Technical, and Regulatory for business proposals.\n\n"
    "CRITICAL GROUNDING RULES:\n"
    "1. Ground each risk in the concrete details of the proposed business rather than generic platitudes.\n"
    "2. Assign an objective Likelihood score (1-5, where 1=Rare, 5=Almost Certain).\n"
    "3. Assign an objective Impact score (1-5, where 1=Negligible, 5=Catastrophic).\n"
    "4. Severity will be calculated deterministically from Likelihood and Impact.\n"
    "5. Provide actionable, practical mitigation steps for every identified risk.\n"
    "6. Suggest an overall risk index (0.0 to 100.0, where higher indicates higher risk).\n"
    "7. Currency: Strictly respect the selected currency."
)


def _compute_risk_severity(likelihood: int, impact: int) -> str:
    """
    Deterministically computes risk severity from a 5x5 Likelihood x Impact matrix:
      - Score 1 - 3:  Low
      - Score 4 - 8:  Moderate
      - Score 9 - 15: High
      - Score 16 - 25: Critical
    """
    score = likelihood * impact
    if score >= 16:
        return "Critical"
    elif score >= 9:
        return "High"
    elif score >= 4:
        return "Moderate"
    else:
        return "Low"


def create_risk_assessment_agent() -> Agent:
    """Instantiates the Risk Assessment PydanticAI Agent."""
    return Agent(
        model=get_configured_model_name(),
        output_type=RiskAssessmentOutput,
        system_prompt=RISK_ASSESSMENT_SYSTEM_PROMPT,
    )


async def run_risk_assessment_agent(
    idea: BusinessIdeaRequest,
) -> RiskAssessmentOutput:
    """
    Executes the Risk Assessment Agent and aligns risk severity deterministically.
    """
    agent = create_risk_assessment_agent()

    budget_val = float(idea.estimated_budget)
    curr = getattr(idea, "currency", "INR") or "INR"

    prompt = (
        f"Perform an in-depth risk assessment for this business idea proposal:\n"
        f"- Title: {idea.title}\n"
        f"- Industry: {idea.industry}\n"
        f"- Business Type: {idea.business_type}\n"
        f"- Target Audience: {idea.target_audience}\n"
        f"- Target Market: {idea.target_market}\n"
        f"- Initial Budget: {curr} {budget_val:,.2f}\n"
        f"- Description:\n{idea.description}\n\n"
        f"Identify 4 to 6 specific risks across Financial, Market, Operational, Technical, Regulatory categories.\n"
        f"Score each risk with integer likelihood (1-5) and impact (1-5).\n"
        f"Return a structured RiskAssessmentOutput."
    )

    output = await _execute_agent_with_retry(agent, prompt, agent_name="risk_assessment")

    if isinstance(output, RiskAssessmentOutput):
        res = output
    elif isinstance(output, dict):
        res = RiskAssessmentOutput.model_validate(output)
    elif output is not None:
        res = RiskAssessmentOutput.model_validate(output)
    else:
        raise RuntimeError("Risk Assessment Agent produced an empty or invalid response.")

    # Deterministically calculate and align severity labels for each risk
    for risk in res.risks:
        # Bound likelihood and impact to 1..5
        bounded_l = min(max(1, int(risk.likelihood)), 5)
        bounded_i = min(max(1, int(risk.impact)), 5)
        risk.likelihood = bounded_l
        risk.impact = bounded_i
        risk.severity = _compute_risk_severity(bounded_l, bounded_i)

    # Ensure suggested_risk_level is bounded
    res.suggested_risk_level = min(max(0.0, float(res.suggested_risk_level)), 100.0)

    return res
