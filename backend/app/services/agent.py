import os
import logging
import asyncio
from typing import Any

from pydantic_ai import Agent

from app.models.schemas import BusinessIdeaRequest, BusinessAnalysisResponse
from app.core.config import settings
from app.services.scoring import calculate_overall_score, derive_verdict
from app.services.gemini_limiter import gemini_limiter


logger = logging.getLogger("uvicorn.error")


SYSTEM_PROMPT = (
    "You are an expert venture capitalist, startup mentor, and market research analyst. "
    "Your objective is to provide a rigorous, constructive, and realistic evaluation of early-stage business proposals.\n\n"
    "Carefully analyze the given business idea across all required dimensions:\n"
    "1. Business Analysis: Provide an executive summary, problem diagnosis, proposed solution, "
    "unique value proposition (UVP), target customer breakdown, operational/technical feasibility, market potential, "
    "and business opportunities.\n"
    "2. Competitors: Identify realistic direct and indirect competitors with their specific strengths and weaknesses.\n"
    "3. SWOT Analysis: Detail strengths, weaknesses, opportunities, and threats as comprehensive lists of actionable points.\n"
    "4. Risks: Identify 3 to 5 critical risks across categories (Financial, Operational, Market, Technical, Regulatory) "
    "with severity levels and practical mitigation plans.\n"
    "5. Viability Scores: Calculate realistic numeric scores from 0.0 to 100.0 for each of the six dimensions:\n"
    "   - market_potential: market demand and addressable size (0-100, higher is better)\n"
    "   - innovation: uniqueness and technological edge (0-100, higher is better)\n"
    "   - competitive_advantage: strength of competitive moat, defensibility, and market positioning (0-100, higher is better)\n"
    "   - financial_feasibility: unit economics, margins, and capital requirements (0-100, higher is better)\n"
    "   - growth_potential: scalability and long-term expansion (0-100, higher is better)\n"
    "   - risk_level: overall risk index where higher indicates higher risk/danger (0-100, where lower is safer)\n"
    "6. Verdict: Must be one of: 'High Potential', 'Moderate Potential', 'Needs Improvement', or 'Low Potential'.\n"
    "7. Recommendations: 3 to 6 practical, prioritized next steps for the founder.\n\n"
    "CRITICAL GROUNDING & FACTUALITY RULES (STRICTLY ENFORCE):\n"
    "1. Currency Preservation: Strictly respect and preserve the user's selected currency format and code (e.g., INR, USD, EUR, GBP, JPY). Never convert currencies implicitly or invent exchange rates.\n"
    "2. Technology-Neutral Feasibility: Frame technical feasibility in technology-neutral architectural terms (e.g., 'a web-based application with backend services and real-time communication protocols'). Do NOT assume, prescribe, or hallucinate specific technologies or frameworks (such as React, Node.js, Python, WebSockets, MongoDB, or PostgreSQL) unless they were explicitly stated by the user in the business proposal.\n"
    "3. No Fabricated or Speculative Statistics: Do NOT invent specific percentages, adoption rates, or speculative market statistics (for instance, do NOT write 'near-100% familiarity with WhatsApp' or speculate exact market dollar figures). Instead, use qualitative, grounded phrasing (e.g., 'WhatsApp is a widely used communication channel across India').\n"
    "4. Cautious & Professional Competitor Claims: Do NOT make absolute, disparaging, or unverified claims about competitors (e.g., do NOT assert that a competitor 'is overly expensive' or 'completely lacks local language support'). Use cautious, comparative phrasing (e.g., 'existing solutions may have higher pricing tiers or workflows less customized for local small-and-medium businesses').\n"
    "5. Generic Software & Partner Recommendations: Avoid naming specific third-party commercial software vendors or POS products (such as Petpooja, Posist, Practo) unless cited by the founder. Instead, recommend generic software categories (e.g., 'Explore partnerships or integrations with established POS, billing, appointment, and business-management software providers').\n"
    "6. Clearly Distinguish Current Features from Future Enhancements: If you recommend advanced capabilities that are not in the founder's initial submission (such as predictive AI wait-time estimation, automated dispatch, or machine learning models), you MUST explicitly label them as 'Potential future enhancement: ...' or 'Future opportunity: ...' so that the founder's MVP scope remains grounded and clear.\n"
    "7. Accessible & Grounded Language: Avoid overly complex, redundant, or academic jargon. Use clear, direct, professional startup terminology (e.g., 'internal strengths and weaknesses, along with external opportunities and threats').\n\n"
    "Maintain an objective, empowering, and realistic tone suitable for college entrepreneurs and seed founders."
)


def create_business_agent() -> Agent:
    """
    Creates and configures the PydanticAI Agent with the Gemini model
    and structured BusinessAnalysisResponse output.
    """
    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""

    if api_key:
        os.environ["GEMINI_API_KEY"] = api_key

    # Format model name for Google Gemini provider
    model_name = settings.GEMINI_MODEL.strip() or "gemini-3.6-flash"

    if not (
        model_name.startswith("google:")
        or model_name.startswith("google-vertex:")
    ):
        model_name = f"google:{model_name}"

    agent: Agent = Agent(
        model=model_name,
        output_type=BusinessAnalysisResponse,
        system_prompt=SYSTEM_PROMPT,
    )

    return agent


async def run_business_analysis(
    idea: BusinessIdeaRequest,
) -> BusinessAnalysisResponse:
    """
    Validates configuration and runs the PydanticAI Gemini business validator agent.
    """

    api_key = settings.GEMINI_API_KEY.strip() if settings.GEMINI_API_KEY else ""

    if not api_key or api_key == "your_gemini_api_key_here":
        raise ValueError(
            "GEMINI_API_KEY is not configured or contains placeholder text. "
            "Please configure a valid GEMINI_API_KEY in backend/.env"
        )

    agent = create_business_agent()

    curr = getattr(idea, "currency", "INR") or "INR"
    user_prompt = (
        f"Analyze this business idea proposal:\n\n"
        f"- Title: {idea.title}\n"
        f"- Industry: {idea.industry}\n"
        f"- Business Model / Type: {idea.business_type}\n"
        f"- Target Audience: {idea.target_audience}\n"
        f"- Target Market: {idea.target_market}\n"
        f"- Estimated Initial Budget: {curr} {idea.estimated_budget:,.2f}\n"
        f"- Business Description:\n{idea.description}\n\n"
        f"IMPORTANT: Strictly adhere to the Grounding & Factuality rules. "
        f"Preserve the currency as {curr}. "
        f"Avoid assuming unstated tech stacks."
    )

    logger.info(
        "Executing business validation via PydanticAI (Model: %s)",
        settings.GEMINI_MODEL,
    )

    # Execute through process-wide shared GeminiRequestLimiter
    output = await gemini_limiter.execute_agent(
        agent,
        user_prompt,
        agent_name="business_analysis",
    )

    analysis_resp: BusinessAnalysisResponse

    if isinstance(output, BusinessAnalysisResponse):
        analysis_resp = output

    elif isinstance(output, dict):
        analysis_resp = BusinessAnalysisResponse.model_validate(output)

    elif output is not None:
        analysis_resp = BusinessAnalysisResponse.model_validate(output)

    else:
        raise RuntimeError(
            "AI agent returned an empty or invalid analysis response."
        )

    # ---------------------------------------------------------
    # Calculate deterministic overall score and verdict
    # ---------------------------------------------------------
    # Risk is inverted:
    # risk_score = 100 - risk_level

    scores = analysis_resp.viability_scores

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

    # ---------------------------------------------------------
    # Overwrite any AI hallucinated overall score or verdict
    # with deterministic values
    # ---------------------------------------------------------

    scores.overall_score = calc_overall_score
    scores.competitive_advantage = comp_adv
    scores.competition = comp_adv

    analysis_resp.verdict = calc_verdict

    logger.info(
        "Deterministic score computed: overall_score=%.1f, "
        "verdict='%s' (risk_level=%.1f -> risk_score=%.1f)",
        calc_overall_score,
        calc_verdict,
        scores.risk_level,
        100.0 - scores.risk_level,
    )

    return analysis_resp