from typing import List, Literal, Optional, Any, Dict
from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict


SUPPORTED_CURRENCIES: Dict[str, str] = {
    "INR": "Indian Rupee",
    "USD": "US Dollar",
    "EUR": "Euro",
    "GBP": "British Pound",
    "JPY": "Japanese Yen",
    "CAD": "Canadian Dollar",
    "AUD": "Australian Dollar",
    "SGD": "Singapore Dollar",
    "AED": "UAE Dirham",
    "CHF": "Swiss Franc",
    "CNY": "Chinese Yuan",
    "HKD": "Hong Kong Dollar",
    "NZD": "New Zealand Dollar",
    "SEK": "Swedish Krona",
    "KRW": "South Korean Won",
    "BRL": "Brazilian Real",
    "MXN": "Mexican Peso",
    "ZAR": "South African Rand",
    "SAR": "Saudi Riyal",
    "MYR": "Malaysian Ringgit",
    "IDR": "Indonesian Rupiah",
    "THB": "Thai Baht",
    "TRY": "Turkish Lira",
    "PLN": "Polish Zloty",
    "PHP": "Philippine Peso",
    "NOK": "Norwegian Krone",
    "DKK": "Danish Krone",
    "VND": "Vietnamese Dong",
    "EGP": "Egyptian Pound",
    "NGN": "Nigerian Naira",
}


class BusinessIdeaRequest(BaseModel):
    """Input schema for validating a business idea submission."""
    title: str = Field(
        ...,
        description="Name or title of the business idea",
        min_length=1,
        max_length=150
    )
    description: str = Field(
        ...,
        description="Detailed description of the business idea and concept",
        min_length=20,
        max_length=5000
    )
    industry: str = Field(
        ...,
        description="Industry or sector (e.g., EdTech, FinTech, HealthTech, E-Commerce)",
        min_length=1,
        max_length=100
    )
    target_audience: str = Field(
        ...,
        description="Primary target user base (e.g., College Students, Small Businesses)",
        min_length=1,
        max_length=150
    )
    target_market: str = Field(
        ...,
        description="Geographical or demographic market (e.g., Urban India, Global, Tier-2 Cities)",
        min_length=1,
        max_length=150
    )
    business_type: str = Field(
        ...,
        description="Business model type (e.g., B2B, B2C, D2C, SaaS, Marketplace)",
        min_length=1,
        max_length=100
    )
    estimated_budget: float = Field(
        ...,
        gt=0,
        description="Estimated initial capital or budget in local currency (must be greater than 0)"
    )
    currency: str = Field(
        default="INR",
        description="ISO 4217 currency code (e.g., 'INR', 'USD', 'EUR', 'GBP', 'JPY')"
    )

    @field_validator("currency")
    @classmethod
    def validate_currency_code(cls, value: Optional[str]) -> str:
        """Validate currency code against maintained ISO 4217 list; defaults to INR."""
        if not value:
            return "INR"
        code = value.strip().upper()
        if code not in SUPPORTED_CURRENCIES:
            supported_sample = ", ".join(sorted(SUPPORTED_CURRENCIES.keys())[:10])
            raise ValueError(
                f"Unsupported currency code '{value}'. Must be a supported ISO 4217 code such as: {supported_sample}..."
            )
        return code

    @field_validator("title", "industry", "target_audience", "target_market", "business_type")
    @classmethod
    def validate_non_blank_string(cls, value: str, info) -> str:
        """Ensure string fields are not empty or solely whitespace."""
        stripped = value.strip()
        if not stripped:
            raise ValueError(f"'{info.field_name}' cannot be empty or contain only whitespace.")
        return stripped

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        """Ensure description has substantive content after stripping whitespace."""
        stripped = value.strip()
        if len(stripped) < 20:
            raise ValueError("Description must be at least 20 characters long to allow thorough analysis.")
        return stripped

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "title": "EcoBite - Smart Meal Planner",
                "description": "An AI-driven mobile app that analyzes leftover ingredients in household fridges to generate zero-waste recipe schedules and automated smart grocery lists.",
                "industry": "FoodTech / Sustainability",
                "target_audience": "Working professionals and young families aiming to cut food waste",
                "target_market": "Metro & Tier-1 Urban Cities",
                "business_type": "B2C Freemium Mobile App",
                "estimated_budget": 15000.0
            }
        }
    )


class BusinessAnalysis(BaseModel):
    """Core analytical assessment breakdown of the business idea."""
    summary: str = Field(..., description="Executive overview of the business idea")
    problem: str = Field(..., description="The fundamental pain point or problem being addressed")
    proposed_solution: str = Field(..., description="How the proposed idea solves the problem")
    unique_value_proposition: str = Field(..., description="What sets this idea apart from existing alternatives")
    target_customers: str = Field(..., description="Detailed profile and characteristics of the target customer segment")
    business_feasibility: str = Field(..., description="Operational and technical feasibility assessment")
    market_potential: str = Field(..., description="Market size, demand trends, and commercial outlook")
    business_opportunities: str = Field(..., description="Identified avenues for monetization, growth, and partnerships")


class Competitor(BaseModel):
    """Profile of a direct or indirect competitor in the market."""
    name: str = Field(..., description="Competitor name")
    description: str = Field(..., description="Overview of what the competitor offers")
    strengths: List[str] = Field(default_factory=list, description="List of key competitor strengths")
    weaknesses: List[str] = Field(default_factory=list, description="List of key competitor weaknesses or vulnerabilities")


class SWOTAnalysis(BaseModel):
    """SWOT (Strengths, Weaknesses, Opportunities, Threats) analysis."""
    strengths: List[str] = Field(default_factory=list, description="Internal advantages and key strengths")
    weaknesses: List[str] = Field(default_factory=list, description="Internal limitations and vulnerabilities")
    opportunities: List[str] = Field(default_factory=list, description="External favorable market trends and opportunities")
    threats: List[str] = Field(default_factory=list, description="External risks, competitors, and regulatory challenges")


class Risk(BaseModel):
    """Specific risk identification and mitigation strategy."""
    category: str = Field(..., description="Category of risk (e.g., Financial, Operational, Market, Technical, Legal)")
    risk: str = Field(..., description="Description of the risk factor")
    severity: str = Field(..., description="Severity rating (e.g., Low, Medium, High, Critical)")
    mitigation: str = Field(..., description="Actionable strategy to eliminate or mitigate the risk")


class ViabilityScores(BaseModel):
    """Quantitative scoring breakdown (0 to 100) for chart and metric visualizations."""
    market_potential: float = Field(..., ge=0, le=100, description="Market demand and size score (0 - 100, higher is better)")
    innovation: float = Field(..., ge=0, le=100, description="Uniqueness and technological edge score (0 - 100, higher is better)")
    competitive_advantage: float = Field(
        ...,
        ge=0,
        le=100,
        description="Defensive moat and competitive edge score (0 - 100, higher is better)"
    )
    financial_feasibility: float = Field(..., ge=0, le=100, description="Cost efficiency and revenue feasibility score (0 - 100, higher is better)")
    growth_potential: float = Field(..., ge=0, le=100, description="Scalability and expansion potential score (0 - 100, higher is better)")
    risk_level: float = Field(..., ge=0, le=100, description="Risk index score (0 - 100, where higher indicates higher risk / lower is safer)")
    overall_score: float = Field(default=0.0, ge=0, le=100, description="Deterministically calculated overall viability score (0 - 100)")
    competition: Optional[float] = Field(
        default=None,
        description="Legacy field preserved for backward compatibility with existing clients and historical records"
    )

    @model_validator(mode="before")
    @classmethod
    def sync_competition_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # If competitive_advantage missing but legacy competition present
            if "competitive_advantage" not in data and "competition" in data:
                data["competitive_advantage"] = data["competition"]
            # If competition missing but competitive_advantage present
            elif "competition" not in data and "competitive_advantage" in data:
                data["competition"] = data["competitive_advantage"]
        return data

    @model_validator(mode="after")
    def ensure_legacy_competition_populated(self) -> "ViabilityScores":
        if self.competition is None:
            self.competition = self.competitive_advantage
        return self


# ==============================================================================
# Multi-Agent Shared Schemas & Evidence Tracking
# ==============================================================================

EvidenceStatus = Literal["verified", "inferred", "assumption", "unverified"]
AgentStatus = Literal["pending", "running", "completed", "failed", "skipped"]


class SourceReference(BaseModel):
    """Structured reference to an external or internal source of evidence."""
    title: str = Field(..., description="Title or headline of the source")
    url: str = Field(..., description="Web URL or identifier of the source")
    source_type: str = Field(
        default="web_search",
        description="Type of source: 'web_search', 'industry_report', 'competitor_website', 'user_input'"
    )
    relevance_summary: Optional[str] = Field(
        default=None,
        description="Concise summary of how this source supports the findings"
    )
    publication_date: Optional[str] = Field(
        default=None,
        description="Publication date if available (e.g., YYYY-MM-DD or year)"
    )
    evidence_status: EvidenceStatus = Field(
        default="verified",
        description="Status: 'verified' (source-backed), 'inferred', 'assumption', or 'unverified'"
    )


class AgentExecutionInfo(BaseModel):
    """Per-agent execution status tracking for workflow observability."""
    agent_name: str = Field(..., description="Identifier name of the agent")
    status: AgentStatus = Field(default="pending", description="Current execution state")
    message: Optional[str] = Field(default=None, description="Concise user-facing status message")
    duration_seconds: Optional[float] = Field(default=None, ge=0.0, description="Execution duration in seconds")
    error_summary: Optional[str] = Field(
        default=None,
        description="Sanitized, non-sensitive summary of any failure"
    )


# --- 1. Market Research Agent Schemas ---
class MarketResearchOutput(BaseModel):
    """Structured findings from the Market Research Agent."""
    summary: str = Field(..., description="Executive market analysis overview")
    target_segments: List[str] = Field(default_factory=list, description="Target customer segments identified")
    demand_signals: List[str] = Field(default_factory=list, description="Observed market demand indicators and trends")
    market_opportunities: List[str] = Field(default_factory=list, description="Identified market growth avenues")
    market_barriers: List[str] = Field(default_factory=list, description="Entry barriers and market frictions")
    key_assumptions: List[str] = Field(default_factory=list, description="Foundational market assumptions requiring validation")
    sources: List[SourceReference] = Field(default_factory=list, description="External sources supporting the market findings")
    evidence_status: EvidenceStatus = Field(default="inferred", description="Overall evidence grounding of findings")
    confidence_score: Optional[float] = Field(default=None, ge=0.0, le=100.0, description="Confidence level (0-100)")
    limitations: List[str] = Field(default_factory=list, description="Explicit research limitations or missing data points")


# --- 2. Competitor Analysis Agent Schemas ---
class DetailedCompetitor(BaseModel):
    """Detailed profile of an individual competitor or traditional alternative."""
    name: str = Field(..., description="Competitor or alternative name")
    category: str = Field(
        default="direct",
        description="Classification: 'direct', 'indirect', or 'traditional_alternative'"
    )
    description: str = Field(..., description="Overview of the competitor offering")
    verified_capabilities: List[str] = Field(default_factory=list, description="Publicly supported capabilities")
    strengths: List[str] = Field(default_factory=list, description="Observed strengths supported by evidence")
    weaknesses: List[str] = Field(default_factory=list, description="Identified vulnerabilities or gaps")
    differentiation_opportunity: Optional[str] = Field(
        default=None,
        description="How the proposed idea differentiates from this competitor"
    )
    source_urls: List[str] = Field(default_factory=list, description="URLs referencing competitor information")
    evidence_status: EvidenceStatus = Field(default="inferred", description="Evidence status for this competitor profile")
    unverified_assumptions: List[str] = Field(default_factory=list, description="Unverified hypotheses regarding this competitor")


class CompetitorAnalysisOutput(BaseModel):
    """Structured findings from the Competitor Analysis Agent."""
    direct_competitors: List[DetailedCompetitor] = Field(default_factory=list, description="Direct competing products/services")
    indirect_competitors: List[DetailedCompetitor] = Field(default_factory=list, description="Indirect alternatives or substitutes")
    landscape_summary: str = Field(default="", description="Overall synthesis of the competitive environment")
    differentiation_factors: List[str] = Field(default_factory=list, description="Key opportunities for distinct differentiation")
    competitive_threats: List[str] = Field(default_factory=list, description="Anticipated competitive hazards and moats to navigate")
    sources: List[SourceReference] = Field(default_factory=list, description="External sources supporting competitor profiles")
    uncertainty_notes: List[str] = Field(default_factory=list, description="Notes on competitor data gaps or assumptions")


# --- 3. Financial Feasibility Agent Schemas ---
class FinancialFeasibilityOutput(BaseModel):
    """Structured assessment from the Financial Feasibility Agent."""
    currency: str = Field(default="INR", description="User's specified currency (strictly preserved, e.g. 'INR')")
    initial_budget: float = Field(..., description="Initial capital or budget provided by user")
    budget_adequacy: str = Field(default="", description="Qualitative evaluation of initial budget sufficiency")
    revenue_streams: List[str] = Field(default_factory=list, description="Potential revenue and monetization streams")
    pricing_assumptions: List[str] = Field(default_factory=list, description="Core assumptions regarding pricing structure")
    startup_costs_estimate: Optional[float] = Field(default=None, description="Estimated one-time startup capital expenses")
    recurring_monthly_costs_estimate: Optional[float] = Field(default=None, description="Estimated recurring monthly operational expenses")
    break_even_units_or_users: Optional[int] = Field(default=None, description="Estimated sales volume or customer count to break even")
    break_even_timeframe_months: Optional[int] = Field(default=None, description="Estimated months to achieve operational break-even")
    gross_margin_estimate: Optional[float] = Field(default=None, ge=0.0, le=100.0, description="Estimated gross margin percentage (0-100)")
    feasibility_assessment: str = Field(default="", description="Feasibility synthesis of the business and unit economics")
    financial_uncertainties: List[str] = Field(default_factory=list, description="Key unknown variables impacting financial projections")
    cost_control_measures: List[str] = Field(default_factory=list, description="Practical recommendations to conserve capital and extend runway")
    missing_financial_inputs: List[str] = Field(default_factory=list, description="Required financial inputs not provided in the proposal")
    assumptions: List[str] = Field(default_factory=list, description="Explicit modeling assumptions used in assessment")


# --- 4. Risk Assessment Agent Schemas ---
class DetailedRisk(BaseModel):
    """Comprehensive risk item with structured severity scoring."""
    name: str = Field(..., description="Short descriptive label for the risk")
    category: str = Field(..., description="Category: 'Financial', 'Market', 'Operational', 'Technical', 'Regulatory'")
    description: str = Field(..., description="In-depth explanation of the hazard or vulnerability")
    likelihood: int = Field(default=3, ge=1, le=5, description="Likelihood score on a 1-5 scale (1=Rare, 5=Almost Certain)")
    impact: int = Field(default=3, ge=1, le=5, description="Impact score on a 1-5 scale (1=Negligible, 5=Catastrophic)")
    severity: str = Field(default="Moderate", description="Calculated severity label: 'Low', 'Moderate', 'High', 'Critical'")
    reason: Optional[str] = Field(default=None, description="Rationale for the assigned likelihood and impact")
    mitigation: str = Field(..., description="Actionable strategy to avoid, transfer, or mitigate this risk")
    evidence_status: EvidenceStatus = Field(default="inferred", description="Evidence status of this risk factor")


class RiskAssessmentOutput(BaseModel):
    """Structured assessment from the Risk Assessment Agent."""
    risks: List[DetailedRisk] = Field(default_factory=list, description="Individual identified risk factors")
    overall_risk_summary: str = Field(default="", description="Synthesis of the risk landscape")
    suggested_risk_level: float = Field(
        default=50.0,
        ge=0.0,
        le=100.0,
        description="Suggested 0-100 risk index (higher=riskier) to inform the viability score"
    )
    uncertainty_notes: List[str] = Field(default_factory=list, description="Key unknowns or speculative risk assumptions")


# --- 5. Strategy and SWOT Agent Schemas ---
class StrategySWOTOutput(BaseModel):
    """Strategic synthesis and SWOT assessment produced from specialist findings."""
    swot: SWOTAnalysis = Field(..., description="Consolidated SWOT analysis matrix")
    executive_summary: str = Field(..., description="Synthesized strategic overview of the business concept")
    refined_problem: str = Field(..., description="Sharpened diagnosis of the core market problem")
    refined_solution: str = Field(..., description="Refined definition of the proposed value proposition")
    unique_value_proposition: str = Field(..., description="Clear strategic differentiator")
    primary_target_segment: str = Field(..., description="Recommended initial wedge or beachhead customer segment")
    differentiation_strategy: str = Field(..., description="Strategic plan to outperform market alternatives")
    short_term_recommendations: List[str] = Field(default_factory=list, description="Immediate 0-3 month execution steps")
    currency: str = Field(
        default="INR",
        description="Canonical ISO 4217 currency code for the evaluation"
    )
    medium_term_recommendations: List[str] = Field(default_factory=list, description="3-12 month strategic milestones")
    future_enhancements: List[str] = Field(default_factory=list, description="Clearly labeled potential future capabilities")
    supporting_evidence_links: List[str] = Field(default_factory=list, description="Key source references anchoring the strategy")


# --- 6. Validation and Consistency Agent Schemas ---
class ValidationIssue(BaseModel):
    """Individual consistency, evidence, or logic issue detected in the analysis."""
    issue_id: str = Field(..., description="Short unique identifier for the issue (e.g. 'ISSUE-01')")
    severity: Literal["info", "warning", "critical"] = Field(
        default="warning",
        description="Issue severity level"
    )
    affected_section: str = Field(..., description="Section containing the issue (e.g. 'Financial', 'Competitor')")
    description: str = Field(..., description="Description of the contradiction, unsupported claim, or inconsistency")
    suggested_correction: Optional[str] = Field(default=None, description="Actionable recommendation to reconcile the issue")
    supporting_reason: Optional[str] = Field(default=None, description="Detailed reasoning why this is flagged as an issue")


class ValidationConsistencyOutput(BaseModel):
    """Validation audit of the multi-agent findings."""
    status: Literal["passed", "passed_with_warnings", "failed"] = Field(
        default="passed",
        description="Overall validation status"
    )
    contradictions_detected: List[ValidationIssue] = Field(default_factory=list, description="Direct semantic or numeric contradictions")
    unsupported_claims: List[ValidationIssue] = Field(default_factory=list, description="Claims lacking verifiable source or data backing")
    missing_evidence_warnings: List[ValidationIssue] = Field(default_factory=list, description="Sections with sparse or absent external evidence")
    reconciliation_notes: List[str] = Field(default_factory=list, description="Notes on adjustments made during validation pass")
    remaining_limitations: List[str] = Field(default_factory=list, description="Persistent limitations or assumptions preserved as warnings")


class BusinessAnalysisResponse(BaseModel):
    """Comprehensive response payload combining all analysis modules."""
    analysis_id: Optional[int] = Field(default=None, description="Database record ID for the saved analysis")
    business_analysis: BusinessAnalysis = Field(..., description="Qualitative business breakdown")
    competitors: List[Competitor] = Field(default_factory=list, description="List of identified market competitors")
    swot: SWOTAnalysis = Field(..., description="SWOT analysis matrix")
    risks: List[Risk] = Field(default_factory=list, description="Identified risks and mitigation recommendations")
    viability_scores: ViabilityScores = Field(..., description="Numerical viability scores for charting and metrics")
    verdict: Literal["High Potential", "Moderate Potential", "Needs Improvement", "Low Potential"] = Field(
        ...,
        description="Concluding validation verdict: 'High Potential', 'Moderate Potential', 'Needs Improvement', or 'Low Potential'"
    )
    recommendations: List[str] = Field(default_factory=list, description="Practical next steps for the founder")
    currency: str = Field(
        default="INR",
        description="Canonical ISO 4217 currency code for the evaluation"
    )

    # Additive fields for multi-agent support (backward compatible with optional defaults)
    sources: List[SourceReference] = Field(
        default_factory=list,
        description="Curated source references supporting the findings"
    )
    agent_statuses: Dict[str, AgentExecutionInfo] = Field(
        default_factory=dict,
        description="Execution status and timing for each specialized agent"
    )
    validation_summary: Optional[ValidationConsistencyOutput] = Field(
        default=None,
        description="Validation audit summary and detected warnings"
    )
    financial_details: Optional[FinancialFeasibilityOutput] = Field(
        default=None,
        description="In-depth financial feasibility breakdown and unit economics"
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "business_analysis": {
                    "summary": "EcoBite leverages AI to generate custom meal recipes from existing fridge contents.",
                    "problem": "Households discard up to 30% of groceries due to poor meal planning.",
                    "proposed_solution": "Smart inventory tracking and recipe recommendation engine.",
                    "unique_value_proposition": "Pantry-first recipe generation with zero-waste optimization.",
                    "target_customers": "Tech-savvy urban millennials and busy families.",
                    "business_feasibility": "High technical feasibility using off-the-shelf mobile frameworks and LLM APIs.",
                    "market_potential": "Food sustainability market is expanding at 14.5% CAGR.",
                    "business_opportunities": "Affiliate revenue from grocery re-ordering and premium nutritionist meal plans."
                },
                "competitors": [
                    {
                        "name": "SuperCook",
                        "description": "Recipe search by ingredient list.",
                        "strengths": ["Large database", "Global brand recognition"],
                        "weaknesses": ["No personalized AI nutrition", "Outdated UI"]
                    }
                ],
                "swot": {
                    "strengths": ["Low upfront infrastructure cost", "Strong environmental appeal"],
                    "weaknesses": ["Relies on active user inventory input"],
                    "opportunities": ["Smart fridge IoT integrations", "Supermarket affiliate partnerships"],
                    "threats": ["Free recipe apps", "User churn after novelty fades"]
                },
                "risks": [
                    {
                        "category": "Operational",
                        "risk": "Friction in manually updating pantry items",
                        "severity": "Medium",
                        "mitigation": "Add receipt scanning and barcode recognition."
                    }
                ],
                "viability_scores": {
                    "market_potential": 85.0,
                    "innovation": 78.0,
                    "competitive_advantage": 70.0,
                    "financial_feasibility": 88.0,
                    "growth_potential": 82.0,
                    "risk_level": 35.0,
                    "overall_score": 81.5
                },
                "verdict": "High Potential",
                "recommendations": [
                    "Develop a lightweight MVP with manual ingredient entry.",
                    "Test with 50 local beta users to measure retention.",
                    "Explore barcode scanner integrations to reduce friction."
                ]
            }
        }
    )


class HistoryItemResponse(BaseModel):
    """Summarized history entry for the History list page."""
    analysis_id: int = Field(..., description="ID of the analysis record")
    business_idea_id: int = Field(..., description="ID of the parent business idea record")
    title: str = Field(..., description="Business idea title")
    industry: str = Field(..., description="Industry or sector")
    target_market: str = Field(..., description="Target location or market")
    business_type: str = Field(..., description="Business model type")
    overall_score: float = Field(..., description="Composite viability score (0 - 100)")
    verdict: str = Field(..., description="Concluding validation verdict")
    currency: str = Field(
        default="INR",
        description="ISO 4217 currency code for this analysis"
    )
    currency: str = Field(
        default="INR",
        description="ISO 4217 currency code for this analysis"
    )
    created_at: datetime = Field(..., description="Timestamp when analysis was created")

    model_config = ConfigDict(from_attributes=True)


class BusinessIdeaDetail(BaseModel):
    """Detailed information about the submitted business idea."""
    id: int
    title: str
    description: str
    industry: str
    target_audience: str
    target_market: str
    business_type: str
    estimated_budget: float
    currency: str = "INR"
    currency: str = "INR"
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SavedAnalysisDetailResponse(BusinessAnalysisResponse):
    """Complete saved analysis with associated business idea metadata."""
    business_idea_id: int = Field(..., description="ID of the associated business idea")
    idea: Optional[BusinessIdeaDetail] = Field(default=None, description="Metadata of the parent idea")
    created_at: Optional[datetime] = Field(default=None, description="Timestamp when analysis was created")

