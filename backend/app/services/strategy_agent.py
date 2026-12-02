"""
Strategy and SWOT Synthesis Agent for AI-Powered Business Idea Validator.
Consolidates findings from Market Research, Competitor Analysis, Financial Feasibility,
and Risk Assessment into an actionable SWOT matrix and refined strategic roadmap.
"""
import logging
from typing import Optional, List

from pydantic_ai import Agent

from app.services.financial_calculations import get_currency_symbol
from app.models.schemas import (
    BusinessIdeaRequest,
    MarketResearchOutput,
    CompetitorAnalysisOutput,
    FinancialFeasibilityOutput,
    RiskAssessmentOutput,
    StrategySWOTOutput,
    SWOTAnalysis,
)
from app.services.gemini_limiter import gemini_limiter
from app.services.specialist_agents import (
    get_configured_model_name,
    _execute_agent_with_retry,
)

logger = logging.getLogger("uvicorn.error")

STRATEGY_SWOT_SYSTEM_PROMPT = (
    "You are a master startup venture strategist and startup board advisor.\n"
    "Your objective is to synthesize findings from four specialist domain agents:\n"
    "1. Market Research (customer segments, demand signals, market barriers, assumptions)\n"
    "2. Competitor Analysis (direct & indirect competitors, strengths, weaknesses, differentiation)\n"
    "3. Financial Feasibility (initial budget, revenue streams, pricing, cost estimates, runway)\n"
    "4. Risk Assessment (multi-category hazards, likelihood, impact, mitigations)\n\n"
    "Produce a unified, highly grounded StrategySWOTOutput:\n"
    "- SWOT Analysis: Clear, distinct bullet points for Strengths, Weaknesses, Opportunities, and Threats.\n"
    "- Internal Factors: Strengths and Weaknesses must derive from the founder's concept, team/tech requirements, and financial realities.\n"
    "- External Factors: Opportunities and Threats must anchor directly in market signals, competitor dynamics, and external risks.\n"
    "- Refined Problem & Solution: Sharpen the core problem statement and proposed value proposition.\n"
    "- Unique Value Proposition (UVP): Articulate a clear, defensible differentiator against identified competitors.\n"
    "- Primary Wedge / Beachhead Segment: Pinpoint the best initial customer niche to target.\n"
    "- Strategic Roadmap:\n"
    "  * short_term_recommendations: 3-5 immediate execution steps (0-3 months: MVP scoping, validation, customer discovery).\n"
    "  * medium_term_recommendations: 2-4 strategic milestones (3-12 months: traction, monetization, scale).\n"
    "  * future_enhancements: Explicitly label potential future capabilities as 'Potential future enhancement: ...' to avoid scope creep.\n\n"
    "CRITICAL GROUNDING RULES:\n"
    "1. CURRENCY PRESERVATION: The founder's budget is in Indian Rupees (₹ / INR). "
    "You MUST preserve this currency label (₹ / INR). Never use '$' or convert to foreign currencies.\n"
    "2. GROUNDED IN EVIDENCE: Do not hallucinate market sizes, growth percentages, or partner software products.\n"
    "3. IDENTIFY GAPS: If critical information is missing from specialist inputs, identify the gap explicitly rather than inventing facts.\n"
    "4. SCORING INTEGRITY: You do not calculate numeric viability scores; viability scoring is strictly deterministic."
)


def create_strategy_swot_agent() -> Agent:
    """Instantiates the Strategy & SWOT PydanticAI Agent."""
    return Agent(
        model=get_configured_model_name(),
        output_type=StrategySWOTOutput,
        system_prompt=STRATEGY_SWOT_SYSTEM_PROMPT,
    )


def _build_strategy_synthesis_prompt(
    idea: BusinessIdeaRequest,
    market: Optional[MarketResearchOutput] = None,
    competitor: Optional[CompetitorAnalysisOutput] = None,
    financial: Optional[FinancialFeasibilityOutput] = None,
    risk: Optional[RiskAssessmentOutput] = None,
) -> str:
    """Constructs a comprehensive contextual prompt aggregating all available specialist findings."""
    curr = (getattr(idea, "currency", "INR") or "INR").upper()
    if curr == "INR":
        budget_str = f"₹{idea.estimated_budget:,.0f} (INR {idea.estimated_budget:,.0f})"
    else:
        sym = get_currency_symbol(curr)
        budget_str = f"{sym}{idea.estimated_budget:,.0f} ({curr} {idea.estimated_budget:,.0f})"

    prompt_parts = [
        f"Synthesize the strategic roadmap and SWOT analysis for this startup proposal:\n",
        f"--- USER PROPOSAL ---",
        f"- Title: {idea.title}",
        f"- Industry: {idea.industry}",
        f"- Business Model: {idea.business_type}",
        f"- Target Audience: {idea.target_audience}",
        f"- Target Market: {idea.target_market}",
        f"- Initial Budget: {budget_str}",
        f"- Concept Description:\n{idea.description}\n",
    ]

    # 1. Market Research Findings
    if market:
        prompt_parts.append("--- SPECIALIST 1: MARKET RESEARCH ---")
        prompt_parts.append(f"Summary: {market.summary}")
        if market.target_segments:
            prompt_parts.append(f"Target Segments: {', '.join(market.target_segments)}")
        if market.demand_signals:
            prompt_parts.append(f"Demand Signals: {'; '.join(market.demand_signals)}")
        if market.market_barriers:
            prompt_parts.append(f"Market Barriers: {'; '.join(market.market_barriers)}")
        if market.key_assumptions:
            prompt_parts.append(f"Key Assumptions: {'; '.join(market.key_assumptions)}")
        if market.limitations:
            prompt_parts.append(f"Limitations: {'; '.join(market.limitations)}")
        prompt_parts.append("")
    else:
        prompt_parts.append("--- SPECIALIST 1: MARKET RESEARCH: [Module unavailable - infer cautiously]\n")

    # 2. Competitor Findings
    if competitor:
        prompt_parts.append("--- SPECIALIST 2: COMPETITOR ANALYSIS ---")
        prompt_parts.append(f"Landscape: {competitor.landscape_summary}")
        for comp in competitor.direct_competitors[:3]:
            prompt_parts.append(
                f"- Competitor (Direct): {comp.name} | Strengths: {', '.join(comp.strengths[:2])} | Weaknesses: {', '.join(comp.weaknesses[:2])}"
            )
        for comp in competitor.indirect_competitors[:2]:
            prompt_parts.append(
                f"- Alternative (Indirect): {comp.name} | Description: {comp.description}"
            )
        if competitor.differentiation_factors:
            prompt_parts.append(f"Differentiation Opportunities: {'; '.join(competitor.differentiation_factors)}")
        if competitor.competitive_threats:
            prompt_parts.append(f"Competitive Threats: {'; '.join(competitor.competitive_threats)}")
        prompt_parts.append("")
    else:
        prompt_parts.append("--- SPECIALIST 2: COMPETITOR ANALYSIS: [Module unavailable - infer cautiously]\n")

    # 3. Financial Feasibility Findings
    if financial:
        prompt_parts.append("--- SPECIALIST 3: FINANCIAL FEASIBILITY ---")
        prompt_parts.append(f"Currency: {financial.currency} | Initial Budget: {financial.initial_budget:,.0f}")
        prompt_parts.append(f"Budget Adequacy: {financial.budget_adequacy}")
        if financial.startup_costs_estimate:
            prompt_parts.append(f"Estimated Startup Costs: {financial.currency} {financial.startup_costs_estimate:,.0f}")
        if financial.recurring_monthly_costs_estimate:
            prompt_parts.append(f"Estimated Monthly Costs: {financial.currency} {financial.recurring_monthly_costs_estimate:,.0f}")
        if financial.revenue_streams:
            prompt_parts.append(f"Revenue Streams: {'; '.join(financial.revenue_streams)}")
        if financial.cost_control_measures:
            prompt_parts.append(f"Cost Controls: {'; '.join(financial.cost_control_measures)}")
        prompt_parts.append("")
    else:
        prompt_parts.append("--- SPECIALIST 3: FINANCIAL FEASIBILITY: [Module unavailable - infer cautiously]\n")

    # 4. Risk Assessment Findings
    if risk:
        prompt_parts.append("--- SPECIALIST 4: RISK ASSESSMENT ---")
        prompt_parts.append(f"Overall Risk Summary: {risk.overall_risk_summary} (Suggested Risk Level: {risk.suggested_risk_level}/100)")
        for r in risk.risks[:4]:
            prompt_parts.append(f"- [{r.category}] {r.name} (Severity: {r.severity}): {r.mitigation}")
        prompt_parts.append("")
    else:
        prompt_parts.append("--- SPECIALIST 4: RISK ASSESSMENT: [Module unavailable - infer cautiously]\n")

    prompt_parts.append(
        "Synthesize these findings into a cohesive, structured StrategySWOTOutput. "
        "Strictly preserve currency as ₹ / INR. Label future capabilities clearly."
    )

    return "\n".join(prompt_parts)


async def run_strategy_swot_agent(
    idea: BusinessIdeaRequest,
    market: Optional[MarketResearchOutput] = None,
    competitor: Optional[CompetitorAnalysisOutput] = None,
    financial: Optional[FinancialFeasibilityOutput] = None,
    risk: Optional[RiskAssessmentOutput] = None,
) -> StrategySWOTOutput:
    """
    Executes the Strategy & SWOT Agent to produce consolidated SWOT and strategic recommendations.
    """
    agent = create_strategy_swot_agent()
    prompt = _build_strategy_synthesis_prompt(
        idea=idea,
        market=market,
        competitor=competitor,
        financial=financial,
        risk=risk,
    )

    output = await _execute_agent_with_retry(agent, prompt, agent_name="strategy_swot")

    if isinstance(output, StrategySWOTOutput):
        res = output
    elif isinstance(output, dict):
        res = StrategySWOTOutput.model_validate(output)
    elif output is not None:
        res = StrategySWOTOutput.model_validate(output)
    else:
        raise RuntimeError("Strategy & SWOT Agent produced an empty or invalid response.")

    # Collect source links from specialists if not populated by agent
    if not res.supporting_evidence_links:
        links: List[str] = []
        if market and market.sources:
            links.extend([s.url for s in market.sources if s.url])
        if competitor and competitor.sources:
            links.extend([s.url for s in competitor.sources if s.url])
        res.supporting_evidence_links = links[:5]

    return res
