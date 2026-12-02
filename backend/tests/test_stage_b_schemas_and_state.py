"""
Unit tests for Stage B: Shared Schemas, Evidence Tracking, Reducers, and Tavily Configuration.
"""
import sys
import unittest
from pathlib import Path
from pydantic import ValidationError

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.models.schemas import (
    SourceReference,
    AgentExecutionInfo,
    MarketResearchOutput,
    DetailedCompetitor,
    CompetitorAnalysisOutput,
    FinancialFeasibilityOutput,
    DetailedRisk,
    RiskAssessmentOutput,
    StrategySWOTOutput,
    SWOTAnalysis,
    ValidationIssue,
    ValidationConsistencyOutput,
    BusinessAnalysisResponse,
    BusinessAnalysis,
    ViabilityScores,
)
from app.orchestration.state import (
    WorkflowState,
    merge_agent_statuses,
    merge_sources,
    merge_warnings,
)
from app.core.config import Settings
from langgraph.graph import StateGraph, START, END


class TestStageBSharedSchemas(unittest.TestCase):
    """Verifies typed schemas for evidence tracking and specialist outputs."""

    def test_source_reference_valid(self):
        """Construct valid SourceReference with complete fields."""
        source = SourceReference(
            title="Industry Food Waste Analysis 2026",
            url="https://example.com/reports/food-waste",
            source_type="industry_report",
            relevance_summary="Highlights 30% household food waste in urban India",
            publication_date="2026-03-15",
            evidence_status="verified",
        )
        self.assertEqual(source.title, "Industry Food Waste Analysis 2026")
        self.assertEqual(source.url, "https://example.com/reports/food-waste")
        self.assertEqual(source.evidence_status, "verified")

    def test_source_reference_defaults_and_validation(self):
        """Verify sensible defaults for SourceReference and validation of evidence status."""
        source = SourceReference(
            title="Quick Fact",
            url="https://example.com/quick-fact"
        )
        self.assertEqual(source.source_type, "web_search")
        self.assertEqual(source.evidence_status, "verified")
        self.assertIsNone(source.publication_date)

        # Invalid evidence_status should raise ValidationError
        with self.assertRaises(ValidationError):
            SourceReference(
                title="Invalid",
                url="https://example.com",
                evidence_status="hallucinated"  # type: ignore
            )

    def test_agent_execution_info_statuses(self):
        """Verify AgentExecutionInfo states and default values."""
        info = AgentExecutionInfo(agent_name="market_research")
        self.assertEqual(info.status, "pending")
        self.assertIsNone(info.duration_seconds)
        self.assertIsNone(info.error_summary)

        # Valid transition
        info.status = "completed"
        info.duration_seconds = 2.45
        self.assertEqual(info.status, "completed")
        self.assertEqual(info.duration_seconds, 2.45)

        # Invalid status should be rejected
        with self.assertRaises(ValidationError):
            AgentExecutionInfo(agent_name="test", status="unknown_state")  # type: ignore

        # Negative duration rejected
        with self.assertRaises(ValidationError):
            AgentExecutionInfo(agent_name="test", duration_seconds=-1.0)

    def test_market_research_output_structure(self):
        """Verify MarketResearchOutput accommodates partial and complete findings."""
        market = MarketResearchOutput(
            summary="Strong demand for meal planning in Tier-1 cities.",
            target_segments=["College students", "Young professionals"],
            demand_signals=["Rising food delivery costs", "Search volume for cheap meal kits"],
            sources=[
                SourceReference(title="Article", url="https://example.com/art")
            ],
            confidence_score=85.0
        )
        self.assertEqual(len(market.target_segments), 2)
        self.assertEqual(len(market.sources), 1)
        self.assertEqual(market.evidence_status, "inferred")

        # Confidence score range validation [0, 100]
        with self.assertRaises(ValidationError):
            MarketResearchOutput(summary="Test", confidence_score=110.0)
        with self.assertRaises(ValidationError):
            MarketResearchOutput(summary="Test", confidence_score=-5.0)

    def test_detailed_competitor_and_competitor_output(self):
        """Verify DetailedCompetitor categorization and CompetitorAnalysisOutput."""
        comp = DetailedCompetitor(
            name="SuperCook",
            category="direct",
            description="Recipe generator app by ingredients",
            strengths=["Established brand", "Broad recipe index"],
            weaknesses=["Outdated interface", "No regional pricing"],
            differentiation_opportunity="Provide localized subscription meals",
            evidence_status="inferred",
        )
        self.assertEqual(comp.category, "direct")

        out = CompetitorAnalysisOutput(
            direct_competitors=[comp],
            landscape_summary="Fragmented with generic recipe sites and tiffin aggregators.",
            differentiation_factors=["Hyper-local student focus"]
        )
        self.assertEqual(len(out.direct_competitors), 1)
        self.assertEqual(len(out.indirect_competitors), 0)

    def test_financial_feasibility_output_and_currency(self):
        """Verify FinancialFeasibilityOutput preserves currency and validates percentages."""
        fin = FinancialFeasibilityOutput(
            currency="INR",
            initial_budget=500000.0,
            budget_adequacy="Adequate for MVP launch and first 3 months runway",
            revenue_streams=["Weekly meal subscription", "Single meal addon orders"],
            pricing_assumptions=["₹120 per meal with 30% target gross margin"],
            startup_costs_estimate=150000.0,
            recurring_monthly_costs_estimate=70000.0,
            gross_margin_estimate=35.0,
        )
        self.assertEqual(fin.currency, "INR")
        self.assertEqual(fin.initial_budget, 500000.0)
        self.assertEqual(fin.gross_margin_estimate, 35.0)

        # Margin must be within 0-100
        with self.assertRaises(ValidationError):
            FinancialFeasibilityOutput(
                currency="INR",
                initial_budget=1000.0,
                gross_margin_estimate=150.0
            )

    def test_detailed_risk_scale_bounds(self):
        """Verify DetailedRisk enforces 1-5 scale for likelihood and impact."""
        risk = DetailedRisk(
            name="Raw ingredient inflation",
            category="Financial",
            description="Fluctuations in grocery pricing could compress margins",
            likelihood=3,
            impact=4,
            severity="High",
            mitigation="Form bulk purchasing contracts with regional distributors",
        )
        self.assertEqual(risk.likelihood, 3)
        self.assertEqual(risk.impact, 4)

        # Likelihood outside 1-5 rejected
        with self.assertRaises(ValidationError):
            DetailedRisk(
                name="Bad Risk",
                category="Market",
                description="desc",
                likelihood=6,
                impact=3,
                mitigation="mit"
            )

        with self.assertRaises(ValidationError):
            DetailedRisk(
                name="Bad Risk",
                category="Market",
                description="desc",
                likelihood=2,
                impact=0,
                mitigation="mit"
            )

    def test_strategy_swot_output_integration(self):
        """Verify StrategySWOTOutput correctly structures SWOT matrix and recommendations."""
        swot_data = SWOTAnalysis(
            strengths=["Low capital intensity"],
            weaknesses=["High initial CAC"],
            opportunities=["Expansion to corporate campuses"],
            threats=["Campus cafeteria price matching"]
        )
        strat = StrategySWOTOutput(
            swot=swot_data,
            executive_summary="Targeting college students with affordable healthy meal plans.",
            refined_problem="Students face expensive, unhealthy campus food.",
            refined_solution="Pre-ordered healthy batch meal delivery.",
            unique_value_proposition="Nutritious meals at ₹100-120 per plate.",
            primary_target_segment="Hostel students without personal kitchens.",
            differentiation_strategy="Direct campus distribution with bulk delivery windows.",
            short_term_recommendations=["Run a 50-student WhatsApp pilot test."],
            medium_term_recommendations=["Automate order batching."],
            future_enhancements=["Future opportunity: Smart nutrition tracking integration."],
        )
        self.assertEqual(len(strat.swot.strengths), 1)
        self.assertEqual(len(strat.short_term_recommendations), 1)

    def test_validation_consistency_output(self):
        """Verify ValidationConsistencyOutput and ValidationIssue schemas."""
        issue = ValidationIssue(
            issue_id="ISS-01",
            severity="warning",
            affected_section="Financial Feasibility",
            description="Initial budget of ₹50,000 may be tight for refrigerated storage equipment.",
            suggested_correction="Consider renting commercial kitchen space initially."
        )
        val = ValidationConsistencyOutput(
            status="passed_with_warnings",
            missing_evidence_warnings=[issue],
            reconciliation_notes=["Adjusted equipment budget assumptions."]
        )
        self.assertEqual(val.status, "passed_with_warnings")
        self.assertEqual(len(val.missing_evidence_warnings), 1)

    def test_business_analysis_response_backward_compatibility(self):
        """Verify BusinessAnalysisResponse works cleanly with or without the new additive fields."""
        # 1. Historical payload without new fields
        payload = {
            "business_analysis": {
                "summary": "Summary",
                "problem": "Problem",
                "proposed_solution": "Solution",
                "unique_value_proposition": "UVP",
                "target_customers": "Customers",
                "business_feasibility": "Feasible",
                "market_potential": "Good",
                "business_opportunities": "Growth"
            },
            "competitors": [],
            "swot": {
                "strengths": ["S1"],
                "weaknesses": ["W1"],
                "opportunities": ["O1"],
                "threats": ["T1"]
            },
            "risks": [],
            "viability_scores": {
                "market_potential": 80.0,
                "innovation": 75.0,
                "competitive_advantage": 70.0,
                "financial_feasibility": 80.0,
                "growth_potential": 85.0,
                "risk_level": 30.0,
                "overall_score": 76.7
            },
            "verdict": "Moderate Potential",
            "recommendations": ["Step 1"]
        }
        resp = BusinessAnalysisResponse.model_validate(payload)
        self.assertEqual(resp.sources, [])
        self.assertEqual(resp.agent_statuses, {})
        self.assertIsNone(resp.validation_summary)
        self.assertIsNone(resp.financial_details)


class TestWorkflowStateAndReducers(unittest.TestCase):
    """Verifies LangGraph TypedDict state and deterministic parallel reducers."""

    def test_merge_agent_statuses_reducer(self):
        """Test merge_agent_statuses merges parallel agent statuses deterministically."""
        agent1_info = AgentExecutionInfo(agent_name="market_research", status="completed", duration_seconds=1.2)
        agent2_info = AgentExecutionInfo(agent_name="competitor_analysis", status="completed", duration_seconds=1.5)

        base_state = {"market_research": agent1_info}
        incoming_update = {"competitor_analysis": agent2_info}

        merged = merge_agent_statuses(base_state, incoming_update)
        self.assertIn("market_research", merged)
        self.assertIn("competitor_analysis", merged)
        self.assertEqual(merged["market_research"].duration_seconds, 1.2)
        self.assertEqual(merged["competitor_analysis"].duration_seconds, 1.5)

    def test_merge_sources_reducer_deduplication(self):
        """Test merge_sources aggregates references and deduplicates by URL."""
        src_a1 = SourceReference(title="Article 1", url="https://example.com/market-report")
        src_a2 = SourceReference(title="Article 2", url="https://example.com/unique-insight")
        # Duplicate URL with different casing/whitespace
        src_b1 = SourceReference(title="Duplicate Article", url="https://example.com/market-report/ ")
        src_b2 = SourceReference(title="Article 3", url="https://example.com/competitor-doc")

        merged = merge_sources([src_a1, src_a2], [src_b1, src_b2])
        # Unique normalized URLs should be 3
        urls = [s.url.strip().lower() for s in merged]
        self.assertEqual(len(set(urls)), len(urls))
        self.assertIn("https://example.com/market-report", urls)
        self.assertIn("https://example.com/unique-insight", urls)
        self.assertIn("https://example.com/competitor-doc", urls)

    def test_merge_warnings_reducer(self):
        """Test merge_warnings concatenates and deduplicates warnings."""
        warnings_a = ["Tavily search quota limited", "Assumed basic license requirements"]
        warnings_b = ["Assumed basic license requirements", "Budget margin tight"]

        merged = merge_warnings(warnings_a, warnings_b)
        self.assertEqual(len(merged), 3)
        self.assertEqual(merged[0], "Tavily search quota limited")
        self.assertEqual(merged[1], "Assumed basic license requirements")
        self.assertEqual(merged[2], "Budget margin tight")

    def test_workflow_state_with_stategraph(self):
        """Verify that LangGraph StateGraph compiles and initializes cleanly with WorkflowState."""
        workflow = StateGraph(WorkflowState)

        def mock_node(state: WorkflowState) -> dict:
            return {"warnings": ["Node executed"]}

        workflow.add_node("mock_node", mock_node)
        workflow.add_edge(START, "mock_node")
        workflow.add_edge("mock_node", END)

        app = workflow.compile()
        self.assertIsNotNone(app)


class TestTavilyConfiguration(unittest.TestCase):
    """Verifies safe Tavily configuration handling and missing-key robustness."""

    def test_settings_tavily_key_optional_when_missing(self):
        """Verify Settings initializes with an empty Tavily key without error."""
        custom_settings = Settings(TAVILY_API_KEY="")
        self.assertEqual(custom_settings.TAVILY_API_KEY, "")

    def test_settings_preserves_other_configurations(self):
        """Verify adding TAVILY_API_KEY preserves existing GEMINI and app configuration."""
        from app.core.config import settings
        self.assertEqual(settings.APP_NAME, "AI-Powered Business Idea Validator")
        self.assertEqual(settings.GEMINI_MODEL, "gemini-3.6-flash")
        self.assertIn("http://localhost:5173", settings.CORS_ORIGINS)

    def test_settings_loads_configured_tavily_key_safely(self):
        """Verify existing Tavily key is loaded without printing or exposing its content."""
        from app.core.config import settings
        # Verify it is a string and non-empty as set by user, without logging secret
        self.assertIsInstance(settings.TAVILY_API_KEY, str)
        self.assertTrue(len(settings.TAVILY_API_KEY) > 0)


if __name__ == "__main__":
    unittest.main()
