"""
Unit and integration tests for Stage D: Specialist Agents and Concurrent Execution.
Covers:
  1. Tavily Research Service (result parsing, deduplication, missing key, timeouts, fallback)
  2. Deterministic Financial Calculations (margins, break-even, runway, scenarios, edge cases)
  3. Four Specialist Agents with Mocked Execution (Market, Competitor, Financial, Risk)
  4. Concurrent Graph Execution, Fan-out/Fan-in, State Aggregation, and Partial Failure Resilience
"""
import sys
import asyncio
from unittest.mock import patch, AsyncMock, MagicMock
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import pytest

from app.models.schemas import (
    BusinessIdeaRequest,
    BusinessAnalysisResponse,
    BusinessAnalysis,
    SWOTAnalysis,
    ViabilityScores,
    Competitor,
    Risk,
    SourceReference,
    MarketResearchOutput,
    CompetitorAnalysisOutput,
    DetailedCompetitor,
    FinancialFeasibilityOutput,
    RiskAssessmentOutput,
    DetailedRisk,
)
from app.services.research_service import (
    normalize_url,
    _parse_tavily_response,
    is_tavily_configured,
    search_web,
    search_market_evidence,
    search_competitor_evidence,
)
from app.services.financial_calculations import (
    calculate_gross_margin,
    calculate_break_even_units,
    calculate_break_even_timeframe_months,
    estimate_runway_months,
    calculate_scenario_projections,
    assess_budget_adequacy,
)
from app.services.specialist_agents import (
    run_market_research_agent,
    run_competitor_analysis_agent,
    run_financial_feasibility_agent,
    run_risk_assessment_agent,
    _compute_risk_severity,
    _execute_agent_with_retry,
)
from app.orchestration.graph import (
    create_workflow_graph,
    compiled_workflow,
    run_business_validation_graph,
    market_research_node,
    competitor_analysis_node,
    financial_feasibility_node,
    risk_assessment_node,
    initialize_node,
    finalize_node,
)
from app.orchestration.state import WorkflowState


def create_sample_idea() -> BusinessIdeaRequest:
    return BusinessIdeaRequest(
        title="EcoBite - Smart Meal Planner",
        description="An AI-driven mobile app that analyzes leftover ingredients to generate zero-waste recipe schedules.",
        industry="FoodTech",
        target_audience="Urban professionals",
        target_market="Metro Cities",
        business_type="Subscription",
        estimated_budget=150000.0,
    )


def create_sample_analysis_response() -> BusinessAnalysisResponse:
    return BusinessAnalysisResponse(
        business_analysis=BusinessAnalysis(
            summary="EcoBite provides zero-waste meal recipes.",
            problem="Pantry waste in urban homes.",
            proposed_solution="Smart ingredient analysis and recipe scheduling.",
            unique_value_proposition="Zero-waste pantry optimization.",
            target_customers="Working millennials.",
            business_feasibility="Feasible via off-the-shelf mobile stack.",
            market_potential="Fast growing urban market.",
            business_opportunities="Grocery affiliate partnerships.",
        ),
        competitors=[
            Competitor(
                name="SuperCook",
                description="Recipe search by ingredient list.",
                strengths=["Large user base"],
                weaknesses=["No local pricing"]
            )
        ],
        swot=SWOTAnalysis(
            strengths=["Low inventory overhead"],
            weaknesses=["User manual entry friction"],
            opportunities=["Smart appliance partnerships"],
            threats=["Free generic recipe apps"]
        ),
        risks=[
            Risk(
                category="Operational",
                risk="User churn after novelty fades",
                severity="Medium",
                mitigation="Gamify waste reduction milestones"
            )
        ],
        viability_scores=ViabilityScores(
            market_potential=80.0,
            innovation=70.0,
            competitive_advantage=65.0,
            financial_feasibility=85.0,
            growth_potential=75.0,
            risk_level=35.0,
            overall_score=73.3,
        ),
        verdict="Moderate Potential",
        recommendations=["Launch MVP with focus on urban professionals."]
    )


# ==============================================================================
# 1. Tavily Research Service Tests
# ==============================================================================

class TestTavilyResearchService:
    """Tests for external Tavily search service, URL normalization, deduplication, and fallbacks."""

    def test_normalize_url_variations(self):
        """Verify URL normalization removes tracking params and normalizes host/scheme."""
        url1 = "https://WWW.Example.com/Path/?utm_source=google&utm_medium=cpc#fragment"
        url2 = "https://www.example.com/path"
        assert normalize_url(url1) == "https://www.example.com/path"
        assert normalize_url(url2) == "https://www.example.com/path"

    def test_parse_tavily_response_deduplication(self):
        """Verify Tavily response parser deduplicates identical URLs and formats SourceReference."""
        raw_response = {
            "results": [
                {
                    "title": "Food Tech Market Trends 2026",
                    "url": "https://industry-reports.org/food-tech?utm_source=twitter",
                    "content": "Food sustainability market is growing at a strong pace.",
                    "published_date": "2026-01-10",
                },
                {
                    "title": "Duplicate Link With Different Query",
                    "url": "https://industry-reports.org/food-tech",
                    "content": "Duplicate entry snippet.",
                    "published_date": "2026-01-10",
                },
                {
                    "title": "Recipe App Analysis",
                    "url": "https://tech-insights.com/recipes",
                    "content": "Recipe applications focus on convenience.",
                    "published_date": "2025-11-20",
                },
            ]
        }

        sources = _parse_tavily_response(raw_response)
        assert len(sources) == 2
        assert sources[0].title == "Food Tech Market Trends 2026"
        assert sources[0].evidence_status == "inferred"
        assert sources[0].publication_date == "2026-01-10"
        assert sources[1].title == "Recipe App Analysis"

    async def test_search_web_unconfigured_key_returns_empty_safely(self):
        """Verify search_web returns empty list when API key is missing or placeholder."""
        with patch("app.services.research_service.settings.TAVILY_API_KEY", ""):
            assert is_tavily_configured() is False
            results = await search_web("food tech trends")
            assert results == []

        with patch("app.services.research_service.settings.TAVILY_API_KEY", "your_tavily_api_key_here"):
            assert is_tavily_configured() is False
            results = await search_web("food tech trends")
            assert results == []

    async def test_search_web_timeout_fallback(self):
        """Verify search_web catches asyncio.TimeoutError and returns empty list gracefully."""
        with patch("app.services.research_service.is_tavily_configured", return_value=True):
            with patch("asyncio.wait_for", side_effect=asyncio.TimeoutError()):
                results = await search_web("food tech trends", timeout_seconds=0.01)
                assert results == []

    async def test_search_web_exception_fallback_without_crash(self):
        """Verify search_web handles unexpected network/API exceptions safely."""
        with patch("app.services.research_service.is_tavily_configured", return_value=True):
            with patch("asyncio.to_thread", side_effect=RuntimeError("Connection refused by provider")):
                results = await search_web("food tech trends")
                assert results == []


# ==============================================================================
# 2. Deterministic Financial Calculations Tests
# ==============================================================================

class TestFinancialCalculations:
    """Tests for deterministic financial arithmetic, zero-denominator safety, and currency preservation."""

    def test_calculate_gross_margin_valid(self):
        """Verify gross margin percentage calculation."""
        # Revenue: 100,000, COGS: 35,000 -> 65.0%
        margin = calculate_gross_margin(100000.0, 35000.0)
        assert margin == 65.0

    def test_calculate_gross_margin_edge_cases(self):
        """Verify zero revenue, negative costs, and None inputs handle division by zero safely."""
        assert calculate_gross_margin(0.0, 1000.0) is None
        assert calculate_gross_margin(-500.0, 200.0) is None
        assert calculate_gross_margin(1000.0, -100.0) is None
        assert calculate_gross_margin(None, 500.0) is None
        assert calculate_gross_margin(1000.0, None) is None

    def test_calculate_break_even_units_valid(self):
        """Verify unit break-even calculation."""
        # Fixed costs: 50,000, Price: 100, Variable Cost: 60 -> CM = 40 -> 50,000 / 40 = 1250 units
        units = calculate_break_even_units(50000.0, 100.0, 60.0)
        assert units == 1250

    def test_calculate_break_even_units_negative_or_zero_margin(self):
        """Verify break-even returns None when unit price does not exceed variable costs."""
        # Price <= variable cost (cannot break even)
        assert calculate_break_even_units(50000.0, 50.0, 60.0) is None
        assert calculate_break_even_units(50000.0, 50.0, 50.0) is None
        assert calculate_break_even_units(-1000.0, 100.0, 50.0) is None
        assert calculate_break_even_units(50000.0, 0.0, 10.0) is None

    def test_estimate_runway_months(self):
        """Verify runway calculation from budget and monthly burn."""
        assert estimate_runway_months(150000.0, 25000.0) == 6
        assert estimate_runway_months(150000.0, 0.0) is None
        assert estimate_runway_months(150000.0, -5000.0) is None
        assert estimate_runway_months(0.0, 25000.0) == 0
        assert estimate_runway_months(None, 25000.0) is None

    def test_calculate_break_even_timeframe_months(self):
        """Verify months to recoup startup capital from monthly profits."""
        assert calculate_break_even_timeframe_months(120000.0, 30000.0) == 4
        assert calculate_break_even_timeframe_months(120000.0, 0.0) is None
        assert calculate_break_even_timeframe_months(120000.0, -5000.0) is None
        assert calculate_break_even_timeframe_months(0.0, 30000.0) == 0

    def test_calculate_scenario_projections(self):
        """Verify conservative, base, and optimistic scenario projections."""
        proj = calculate_scenario_projections(
            base_monthly_revenue=50000.0,
            base_monthly_costs=30000.0,
            currency="INR",
        )
        assert proj["status"] == "calculated"
        scenarios = proj["scenarios"]
        assert "conservative" in scenarios
        assert "base_case" in scenarios
        assert "optimistic" in scenarios

        # Base case: rev=50k, costs=30k -> net=20k
        assert scenarios["base_case"]["monthly_net_profit"] == 20000.0
        # Conservative: rev=40k (-20%), costs=34.5k (+15%) -> net=5.5k
        assert scenarios["conservative"]["monthly_net_profit"] == 5500.0
        # Optimistic: rev=62.5k (+25%), costs=27k (-10%) -> net=35.5k
        assert scenarios["optimistic"]["monthly_net_profit"] == 35500.0

    def test_assess_budget_adequacy_currency_preservation(self):
        """Verify budget adequacy strictly preserves ₹ / INR."""
        # Strong cushion
        res_strong = assess_budget_adequacy(150000.0, 80000.0, currency="INR")
        assert "₹" in res_strong
        assert "Strong" in res_strong

        # Constrained
        res_constrained = assess_budget_adequacy(50000.0, 100000.0, currency="INR")
        assert "₹" in res_constrained
        assert "Constrained" in res_constrained


# ==============================================================================
# 3. Specialist Agents Tests (Mocked LLM)
# ==============================================================================

class TestSpecialistAgents:
    """Tests for each of the four specialist agents using mocked PydanticAI model output."""

    async def test_market_research_agent_output(self):
        """Verify Market Research Agent executes and returns structured MarketResearchOutput."""
        idea = create_sample_idea()
        mock_output = MarketResearchOutput(
            summary="Strong growing demand for urban meal planning.",
            target_segments=["Tech workers", "Dual-income households"],
            demand_signals=["Increasing searches for zero-waste recipes"],
            market_opportunities=["Grocery partner affiliates"],
            market_barriers=["High habit change friction"],
            key_assumptions=["Users willing to log leftover ingredients"],
            sources=[
                SourceReference(
                    title="Pantry Waste Report",
                    url="https://report.org/waste",
                    source_type="web_search",
                )
            ],
            limitations=["No regional survey data available"],
        )

        with patch("app.services.specialist_agents._execute_agent_with_retry", new_callable=AsyncMock, return_value=mock_output):
            result = await run_market_research_agent(idea)
            assert isinstance(result, MarketResearchOutput)
            assert len(result.target_segments) == 2
            assert result.summary == "Strong growing demand for urban meal planning."
            assert len(result.sources) == 1
            assert len(result.limitations) == 1

    async def test_competitor_analysis_agent_output(self):
        """Verify Competitor Analysis Agent returns structured CompetitorAnalysisOutput."""
        idea = create_sample_idea()
        mock_output = CompetitorAnalysisOutput(
            direct_competitors=[
                DetailedCompetitor(
                    name="SuperCook",
                    category="direct",
                    description="Recipe search by ingredient list.",
                    strengths=["Broad recipe database"],
                    weaknesses=["No local grocery pricing or pantry expiry alerts"],
                    differentiation_opportunity="Focus on localized pantry tracking and expiry minimization.",
                )
            ],
            indirect_competitors=[],
            landscape_summary="Fragmented competitive landscape with generic recipe engines.",
            differentiation_factors=["Pantry inventory integration"],
            competitive_threats=["Free generic apps adding AI features"],
        )

        with patch("app.services.specialist_agents._execute_agent_with_retry", new_callable=AsyncMock, return_value=mock_output):
            result = await run_competitor_analysis_agent(idea)
            assert isinstance(result, CompetitorAnalysisOutput)
            assert len(result.direct_competitors) == 1
            assert result.direct_competitors[0].name == "SuperCook"
            assert result.differentiation_factors[0] == "Pantry inventory integration"

    async def test_financial_feasibility_agent_arithmetic_enforcement(self):
        """Verify Financial Feasibility Agent enforces INR currency and applies deterministic runway/adequacy."""
        idea = create_sample_idea()
        mock_output = FinancialFeasibilityOutput(
            currency="INR",
            initial_budget=150000.0,
            startup_costs_estimate=75000.0,
            recurring_monthly_costs_estimate=15000.0,
            revenue_streams=["Monthly premium subscription"],
            pricing_assumptions=["₹199 per month for premium features"],
            assumptions=[],
        )

        with patch("app.services.specialist_agents._execute_agent_with_retry", new_callable=AsyncMock, return_value=mock_output):
            result = await run_financial_feasibility_agent(idea)
            assert isinstance(result, FinancialFeasibilityOutput)
            assert result.currency == "INR"
            assert result.initial_budget == 150000.0
            # Deterministic budget adequacy applied
            assert "Strong" in result.budget_adequacy
            # Deterministic runway calculated and appended: 150,000 // 15,000 = 10 months
            assert any("10 months" in asm for asm in result.assumptions)

    async def test_risk_assessment_agent_deterministic_severity(self):
        """Verify Risk Assessment Agent aligns risk severity deterministically from Likelihood x Impact."""
        idea = create_sample_idea()
        mock_output = RiskAssessmentOutput(
            risks=[
                DetailedRisk(
                    name="Regulatory Data Privacy",
                    category="Regulatory",
                    description="Handling personal dietary data without consent.",
                    likelihood=1,
                    impact=2,
                    severity="Unknown",  # Will be calculated to Low
                    mitigation="Store data locally with explicit user opt-in.",
                ),
                DetailedRisk(
                    name="High User Churn",
                    category="Operational",
                    description="Users stop logging ingredients after 2 weeks.",
                    likelihood=4,
                    impact=4,
                    severity="Unknown",  # Will be calculated to Critical (16)
                    mitigation="Add receipt scanning and push notification gamification.",
                ),
            ],
            overall_risk_summary="Moderate operational risk driven by user retention friction.",
            suggested_risk_level=42.0,
        )

        with patch("app.services.specialist_agents._execute_agent_with_retry", new_callable=AsyncMock, return_value=mock_output):
            result = await run_risk_assessment_agent(idea)
            assert isinstance(result, RiskAssessmentOutput)
            assert len(result.risks) == 2
            # 1 * 2 = 2 -> Low
            assert result.risks[0].severity == "Low"
            # 4 * 4 = 16 -> Critical
            assert result.risks[1].severity == "Critical"
            assert result.suggested_risk_level == 42.0

    async def test_agent_retry_on_gemini_503(self):
        """Verify _execute_agent_with_retry handles temporary 503 error and succeeds on retry."""
        mock_agent = MagicMock()
        mock_res = MagicMock()
        mock_res.output = "Success"

        call_count = 0

        async def fake_run(prompt):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("503 Service Unavailable: High load")
            return mock_res

        mock_agent.run = fake_run

        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            output = await _execute_agent_with_retry(mock_agent, "test prompt")
            assert output == "Success"
            assert call_count == 2
            mock_sleep.assert_called_once_with(1)


# ==============================================================================
# 4. Concurrent Graph Execution & LangGraph Aggregation Tests
# ==============================================================================

class TestConcurrentGraphExecution:
    """Tests for concurrent fan-out, fan-in join, state reducers, and partial failure resilience."""

    @pytest.fixture(autouse=True)
    def mock_stage_e_agents(self):
        from app.models.schemas import StrategySWOTOutput, ValidationConsistencyOutput
        mock_strat = StrategySWOTOutput(
            swot=SWOTAnalysis(strengths=["S"], weaknesses=["W"], opportunities=["O"], threats=["T"]),
            executive_summary="Summary",
            refined_problem="Problem",
            refined_solution="Solution",
            unique_value_proposition="UVP",
            primary_target_segment="Target",
            differentiation_strategy="Diff",
            short_term_recommendations=["Rec 1"],
            medium_term_recommendations=["Rec 2"],
            future_enhancements=[],
            supporting_evidence_links=[],
        )
        mock_val = ValidationConsistencyOutput(status="passed")

        with patch("app.orchestration.graph.run_strategy_swot_agent", new_callable=AsyncMock, return_value=mock_strat), \
             patch("app.orchestration.graph.validate_analysis_consistency", new_callable=AsyncMock, return_value=mock_val):
            yield

    async def test_concurrent_specialist_aggregation_in_graph(self):
        """Verify graph runs 4 specialists in parallel and aggregates all outputs into state and final response."""
        idea = create_sample_idea()
        mock_analysis = create_sample_analysis_response()

        mock_m = MarketResearchOutput(
            summary="Market summary",
            target_segments=["Segment A"],
            sources=[SourceReference(title="Market Source", url="https://mkt.org/report")]
        )
        mock_c = CompetitorAnalysisOutput(
            direct_competitors=[
                DetailedCompetitor(name="Comp 1", description="Desc", strengths=["Fast"])
            ],
            sources=[SourceReference(title="Comp Source", url="https://comp.org/info")]
        )
        mock_f = FinancialFeasibilityOutput(
            initial_budget=150000.0,
            currency="INR",
            startup_costs_estimate=60000.0,
        )
        mock_r = RiskAssessmentOutput(
            risks=[DetailedRisk(name="Risk 1", category="Technical", description="D", likelihood=3, impact=3, mitigation="M")],
            suggested_risk_level=35.0,
        )

        with patch("app.orchestration.graph.run_market_research_agent", new_callable=AsyncMock, return_value=mock_m), \
             patch("app.orchestration.graph.run_competitor_analysis_agent", new_callable=AsyncMock, return_value=mock_c), \
             patch("app.orchestration.graph.run_financial_feasibility_agent", new_callable=AsyncMock, return_value=mock_f), \
             patch("app.orchestration.graph.run_risk_assessment_agent", new_callable=AsyncMock, return_value=mock_r), \
             patch("app.orchestration.graph.run_business_analysis", new_callable=AsyncMock, return_value=mock_analysis), \
             patch("app.orchestration.graph.search_market_evidence", new_callable=AsyncMock, return_value=mock_m.sources), \
             patch("app.orchestration.graph.search_competitor_evidence", new_callable=AsyncMock, return_value=mock_c.sources):

            result = await run_business_validation_graph(idea)

            assert isinstance(result, BusinessAnalysisResponse)

            # Check that agent_statuses has entries for all agents
            statuses = result.agent_statuses
            assert "market_research" in statuses
            assert statuses["market_research"].status == "completed"
            assert "competitor_analysis" in statuses
            assert statuses["competitor_analysis"].status == "completed"
            assert "financial_feasibility" in statuses
            assert statuses["financial_feasibility"].status == "completed"
            assert "risk_assessment" in statuses
            assert statuses["risk_assessment"].status == "completed"
            assert "business_analysis" in statuses
            assert statuses["business_analysis"].status == "completed"

            # Check sources aggregated via merge_sources reducer
            assert len(result.sources) == 2
            source_urls = [s.url for s in result.sources]
            assert "https://mkt.org/report" in source_urls
            assert "https://comp.org/info" in source_urls

            # Check financial details attached
            assert result.financial_details is not None
            assert result.financial_details.initial_budget == 150000.0
            assert result.financial_details.currency == "INR"

    async def test_independent_specialist_failure_resilience(self):
        """Verify that when one specialist fails, other specialists and workflow complete successfully."""
        idea = create_sample_idea()
        mock_analysis = create_sample_analysis_response()

        mock_c = CompetitorAnalysisOutput(
            direct_competitors=[DetailedCompetitor(name="Comp 1", description="Desc")]
        )
        mock_f = FinancialFeasibilityOutput(initial_budget=150000.0, currency="INR")
        mock_r = RiskAssessmentOutput(suggested_risk_level=35.0)

        # Market research fails, but other agents succeed
        with patch("app.orchestration.graph.run_market_research_agent", new_callable=AsyncMock, side_effect=RuntimeError("Market Research Service Timeout")), \
             patch("app.orchestration.graph.run_competitor_analysis_agent", new_callable=AsyncMock, return_value=mock_c), \
             patch("app.orchestration.graph.run_financial_feasibility_agent", new_callable=AsyncMock, return_value=mock_f), \
             patch("app.orchestration.graph.run_risk_assessment_agent", new_callable=AsyncMock, return_value=mock_r), \
             patch("app.orchestration.graph.run_business_analysis", new_callable=AsyncMock, return_value=mock_analysis), \
             patch("app.orchestration.graph.search_market_evidence", new_callable=AsyncMock, return_value=[]), \
             patch("app.orchestration.graph.search_competitor_evidence", new_callable=AsyncMock, return_value=[]):

            result = await run_business_validation_graph(idea)

            # Workflow did not crash
            assert isinstance(result, BusinessAnalysisResponse)

            # Market research status is recorded as failed
            statuses = result.agent_statuses
            assert statuses["market_research"].status == "failed"
            assert "Market Research Service Timeout" in (statuses["market_research"].error_summary or "")

            # Other specialists completed successfully
            assert statuses["competitor_analysis"].status == "completed"
            assert statuses["financial_feasibility"].status == "completed"
            assert statuses["risk_assessment"].status == "completed"
            assert statuses["business_analysis"].status == "completed"

    async def test_state_isolation_between_concurrent_executions(self):
        """Verify multiple analysis graph executions maintain isolated states without cross-contamination."""
        idea1 = create_sample_idea()
        idea2 = BusinessIdeaRequest(
            title="SaaS EdTech Platform",
            description="Automated homework feedback for high school teachers.",
            industry="EdTech",
            target_audience="Teachers",
            target_market="National",
            business_type="B2B SaaS",
            estimated_budget=300000.0,
        )

        resp1 = create_sample_analysis_response()
        resp2 = create_sample_analysis_response()
        resp2.business_analysis.summary = "EdTech summary"

        mock_f1 = FinancialFeasibilityOutput(initial_budget=150000.0, currency="INR")
        mock_f2 = FinancialFeasibilityOutput(initial_budget=300000.0, currency="INR")

        with patch("app.orchestration.graph.run_business_analysis", new_callable=AsyncMock, side_effect=[resp1, resp2]), \
             patch("app.orchestration.graph.run_market_research_agent", new_callable=AsyncMock, return_value=MarketResearchOutput(summary="M")), \
             patch("app.orchestration.graph.run_competitor_analysis_agent", new_callable=AsyncMock, return_value=CompetitorAnalysisOutput()), \
             patch("app.orchestration.graph.run_financial_feasibility_agent", new_callable=AsyncMock, side_effect=[mock_f1, mock_f2]), \
             patch("app.orchestration.graph.run_risk_assessment_agent", new_callable=AsyncMock, return_value=RiskAssessmentOutput()), \
             patch("app.orchestration.graph.search_market_evidence", new_callable=AsyncMock, return_value=[]), \
             patch("app.orchestration.graph.search_competitor_evidence", new_callable=AsyncMock, return_value=[]):

            res1 = await run_business_validation_graph(idea1)
            res2 = await run_business_validation_graph(idea2)

            assert res1.business_analysis.summary == "EcoBite provides zero-waste meal recipes."
            assert res2.business_analysis.summary == "EdTech summary"
            assert res1.financial_details.initial_budget == 150000.0
            assert res2.financial_details.initial_budget == 300000.0
