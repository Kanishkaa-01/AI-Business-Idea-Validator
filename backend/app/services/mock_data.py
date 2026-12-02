from app.models.schemas import (
    AIAnalysisResponse,
    Competitor,
    SWOTAnalysis,
    Risk,
    ViabilityScores,
)


def get_mock_analysis(idea) -> AIAnalysisResponse:
    """
    Idea-aware mock analysis used when Gemini is unavailable.

    This is fallback/demo data, not AI-generated content.
    The submitted business idea is used to make the fallback
    analysis relevant to the user's input.
    """

    title = idea.title
    industry = idea.industry
    business_type = idea.business_type
    target_audience = idea.target_audience
    target_market = idea.target_market
    budget = idea.estimated_budget
    description = idea.description

    # ---------------------------------------------------------
    # BUSINESS ANALYSIS
    # ---------------------------------------------------------

    business_analysis = {
        "executive_summary": (
            f"{title} is a {business_type.lower()} business concept "
            f"targeting {target_audience} in {target_market}. "
            f"The concept operates within the {industry} sector "
            f"and aims to address the needs described in the submitted idea."
        ),
        "market_problem": (
            f"The business addresses a potential problem or unmet need "
            f"among {target_audience}. The submitted concept focuses on "
            f"providing a solution that may improve convenience, "
            f"accessibility, affordability, or customer experience."
        ),
        "proposed_solution": (
            f"{title} proposes a {business_type.lower()} solution "
            f"for {target_audience}. The submitted description is: "
            f"{description}"
        ),
        "unique_value_proposition": (
            f"The proposed value comes from addressing the specific needs "
            f"of {target_audience} through a solution designed for the "
            f"{industry} market."
        ),
        "target_customer_profile": (
            f"The primary target customers are {target_audience} "
            f"within or served from {target_market}."
        ),
        "business_operational_feasibility": (
            f"The concept would require appropriate operational processes, "
            f"resources, suppliers or service providers, and customer "
            f"management capabilities. The estimated initial budget is "
            f"₹{budget:,.0f}."
        ),
        "market_potential_size": (
            f"The concept has potential to address demand within the "
            f"{industry} sector in {target_market}. Actual market size "
            f"should be validated through customer research and reliable "
            f"market data."
        ),
        "business_opportunities_expansion_vectors": (
            f"Potential expansion opportunities include reaching additional "
            f"customer segments, expanding beyond {target_market}, "
            f"introducing additional offerings, and developing partnerships."
        ),
    }

    # ---------------------------------------------------------
    # COMPETITORS
    # ---------------------------------------------------------

    competitors = [
        Competitor(
            name="Existing Industry Providers",
            description=(
                f"Existing businesses operating in the {industry} sector "
                f"that provide similar or substitute products or services."
            ),
            strengths=[
                "Existing customer base",
                "Established operations",
                "Market familiarity",
            ],
            weaknesses=[
                "May not focus specifically on the target audience",
                "Existing processes may be less flexible",
                "Potentially limited personalization",
            ],
        ),
        Competitor(
            name="Local and Regional Alternatives",
            description=(
                f"Local businesses and service providers operating in "
                f"{target_market} that may serve similar customer needs."
            ),
            strengths=[
                "Local market knowledge",
                "Customer accessibility",
                "Established local relationships",
            ],
            weaknesses=[
                "Limited geographic reach",
                "Potentially smaller product or service range",
                "May have limited scalability",
            ],
        ),
    ]

    # ---------------------------------------------------------
    # SWOT ANALYSIS
    # ---------------------------------------------------------

    swot = SWOTAnalysis(
        strengths=[
            f"Addresses a potential need among {target_audience}",
            f"Focused on the {industry} sector",
            "Can be tested through a smaller initial launch",
        ],
        weaknesses=[
            "Requires customer validation before scaling",
            "Initial resources may limit operational capacity",
            "Customer adoption may take time",
        ],
        opportunities=[
            f"Expansion within {target_market}",
            "Additional customer segments",
            "Partnership opportunities",
            "Product or service diversification",
        ],
        threats=[
            "Competition from existing providers",
            "Changes in customer preferences",
            "Operating cost increases",
            "Regulatory or market changes",
        ],
    )

    # ---------------------------------------------------------
    # RISKS
    # ---------------------------------------------------------

    risks = [
        Risk(
            category="Market",
            risk=(
                f"Customer demand for {title} may be lower than expected."
            ),
            severity="Medium",
            mitigation=(
                "Conduct customer surveys and launch a small pilot "
                "before significant expansion."
            ),
        ),
        Risk(
            category="Financial",
            risk=(
                "Initial operating and customer acquisition costs "
                "may affect profitability."
            ),
            severity="Medium",
            mitigation=(
                "Track operating costs carefully and validate pricing "
                "before scaling."
            ),
        ),
        Risk(
            category="Operational",
            risk=(
                "Maintaining consistent product or service quality "
                "may become challenging as demand increases."
            ),
            severity="High",
            mitigation=(
                "Create standardized operational processes and "
                "monitor service quality."
            ),
        ),
        Risk(
            category="Competitive",
            risk=(
                "Established businesses may offer similar products "
                "or services."
            ),
            severity="Medium",
            mitigation=(
                "Develop clear differentiation based on customer needs "
                "and continuously validate the value proposition."
            ),
        ),
    ]

    # ---------------------------------------------------------
    # VIABILITY SCORES
    # ---------------------------------------------------------

    viability_scores = ViabilityScores(
        market_potential=65,
        innovation=50,
        competitive_advantage=50,
        financial_feasibility=55,
        growth_potential=60,
        risk_level=50,
    )

    # ---------------------------------------------------------
    # RECOMMENDATIONS
    # ---------------------------------------------------------

    recommendations = [
        f"Validate demand for {title} through customer research.",
        f"Start with a small pilot in {target_market}.",
        "Test pricing and customer willingness to pay.",
        "Identify the most important operational requirements.",
        "Track customer feedback before expanding the business.",
    ]

    # ---------------------------------------------------------
    # RETURN AI ANALYSIS RESPONSE
    # ---------------------------------------------------------

    return AIAnalysisResponse(
        business_analysis=business_analysis,
        competitors=competitors,
        swot=swot,
        risks=risks,
        viability_scores=viability_scores,
        recommendations=recommendations,
    )