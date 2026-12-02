"""
Unit and integration tests for Stage E: Strategy, SWOT and Validation Agents.
Covers:
  1. Strategy & SWOT Agent (synthesis, grounding, missing specialist resilience)
  2. Validation & Consistency Agent (deterministic rules, semantic contradictions, unsupported claims)
  3. Bounded Single-Pass Correction (trigger conditions, currency/budget reconciliation, at most 1 pass)
  4. Complete LangGraph Execution with all Six Agents and Full Response Aggregation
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
    StrategySWOTOutput,
    ValidationConsistencyOutput,
    ValidationIssue,
)
from app.services.strategy_agent import (
    run_strategy_swot_agent,
    _build_strategy_synthesis_prompt,
)
from app.services.validation_agent import (
    perform_deterministic_validation,
    run_validation_agent,
    validate_analysis_consistency,
    reconcile_contradictions,
)
from app.orchestration.graph import (
    create_workflow_graph,
    compiled_workflow,
    run_business_validation_graph,
    strategy_swot_node,
    validation_node,
    correction_node,
    should_correct,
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


def create_sample_specialist_outputs():
    market = MarketResearchOutput(
        summary="High demand for food waste reduction among urban households.",
        target_segments=["Tech workers", "Dual-income families"],
        demand_signals=["Rising food costs", "Urban sustainability focus"],
        market_opportunities=["Affiliate tie-ups with grocery delivery"],
        market_barriers=["Habit inertia"],
        key_assumptions=["Users will log ingredients consistently"],
        sources=[SourceReference(title="Food Waste 2026", url="https://eco-report.org/food-waste")],
        limitations=["Limited regional tier-2 data"],
    )

    competitor = CompetitorAnalysisOutput(
        direct_competitors=[
            DetailedCompetitor(
                name="SuperCook",
                category="direct",
                description="Recipe search by ingredient list.",
                strengths=["Global brand"],
                weaknesses=["No local grocery pricing or pantry alerts"],
                differentiation_opportunity="Hyperlocal grocery pricing and expiry alerts.",
            )
        ],
        landscape_summary="Dominated by generic recipe search engines.",
        differentiation_factors=["Pantry expiry minimization"],
        competitive_threats=["Free generic apps"],
        sources=[SourceReference(title="Recipe Market", url="https://tech-benchmarks.com/recipe-apps")],
    )

    financial = FinancialFeasibilityOutput(
        currency="INR",
        initial_budget=150000.0,
        budget_adequacy="Strong: Initial budget covers estimated setup costs.",
        startup_costs_estimate=70000.0,
        recurring_monthly_costs_estimate=15000.0,
        revenue_streams=["Monthly premium subscription"],
        pricing_assumptions=["₹199 per month"],
        assumptions=["Estimated initial operational runway: ~10 months"],
    )

    risk = RiskAssessmentOutput(
        risks=[
            DetailedRisk(
                name="High User Churn",
                category="Operational",
                description="Users stop logging ingredients after 2 weeks.",
                likelihood=4,
                impact=3,
                severity="High",
                mitigation="Gamify waste reduction milestones and push expiry alerts.",
            ),
            DetailedRisk(
                name="Ingredient Database Gaps",
                category="Technical",
                description="Uncommon regional ingredients not recognized.",
                likelihood=2,
                impact=2,
                severity="Low",
                mitigation="Enable crowdsourced ingredient additions.",
            ),
        ],
        overall_risk_summary="Moderate operational risk driven by user habit retention.",
        suggested_risk_level=38.0,
    )

    return market, competitor, financial, risk


def create_sample_strategy_output():
    return StrategySWOTOutput(
        swot=SWOTAnalysis(
            strengths=["Low asset overhead", "Unique pantry-first zero waste positioning"],
            weaknesses=["Manual entry friction for new users"],
            opportunities=["Smart appliance partnerships", "Local grocery store integrations"],
            threats=["Large search engines adding recipe features"],
        ),
        executive_summary="EcoBite empowers urban households to eliminate food waste through smart meal schedules.",
        refined_problem="Urban households discard significant groceries due to poor meal visibility.",
        refined_solution="Pantry-aware recipe generator minimizing food expiration.",
        unique_value_proposition="Zero-waste pantry optimization tailored for Indian households.",
        primary_target_segment="Urban working couples in metro cities.",
        differentiation_strategy="Focus on localized pantry tracking and expiry minimization.",
        short_term_recommendations=[
            "Launch MVP with 100 urban users in Bangalore",
            "Implement barcode receipt scanning",
            "Establish baseline retention metrics",
        ],
        medium_term_recommendations=[
            "Introduce ₹199/month premium subscription",
            "Integrate grocery delivery partner APIs",
        ],
        future_enhancements=[
            "Smart fridge IoT sensor integration",
            "Predictive AI grocery re-ordering",
        ],
        supporting_evidence_links=[
            "https://eco-report.org/food-waste",
            "https://tech-benchmarks.com/recipe-apps",
        ],
    )


# ==============================================================================
# 1. Strategy & SWOT Agent Tests
# ==============================================================================

class TestStrategySWOTAgent:
    """Tests for Strategy & SWOT Agent synthesis, grounding, and missing specialist handling."""

    def test_build_strategy_prompt_includes_specialist_data(self):
        """Verify prompt builder aggregates all 4 specialist outputs and original proposal."""
        idea = create_sample_idea()
        market, competitor, financial, risk = create_sample_specialist_outputs()

        prompt = _build_strategy_synthesis_prompt(
            idea=idea,
            market=market,
            competitor=competitor,
            financial=financial,
            risk=risk,
        )

        assert "EcoBite - Smart Meal Planner" in prompt
        assert "₹150,000" in prompt
        assert "High demand for food waste reduction" in prompt
        assert "SuperCook" in prompt
        assert "High User Churn" in prompt
        assert "INR" in prompt

    def test_build_strategy_prompt_handles_missing_specialists(self):
        """Verify prompt builder handles None specialist outputs without throwing."""
        idea = create_sample_idea()
        prompt = _build_strategy_synthesis_prompt(
            idea=idea,
            market=None,
            competitor=None,
            financial=None,
            risk=None,
        )

        assert "EcoBite - Smart Meal Planner" in prompt
        assert "Module unavailable" in prompt

    async def test_run_strategy_swot_agent_output_schema(self):
        """Verify Strategy & SWOT Agent returns structured StrategySWOTOutput."""
        idea = create_sample_idea()
        market, competitor, financial, risk = create_sample_specialist_outputs()
        mock_output = create_sample_strategy_output()

        with patch("app.services.strategy_agent._execute_agent_with_retry", new_callable=AsyncMock, return_value=mock_output):
            result = await run_strategy_swot_agent(
                idea=idea,
                market=market,
                competitor=competitor,
                financial=financial,
                risk=risk,
            )

            assert isinstance(result, StrategySWOTOutput)
            assert len(result.swot.strengths) == 2
            assert len(result.short_term_recommendations) == 3
            assert len(result.future_enhancements) == 2
            assert result.unique_value_proposition == "Zero-waste pantry optimization tailored for Indian households."
            assert len(result.supporting_evidence_links) == 2

    async def test_strategy_swot_node_failure_resilience(self):
        """Verify strategy_swot_node handles execution failure without breaking workflow."""
        idea = create_sample_idea()
        state: WorkflowState = {"business_idea": idea}

        with patch("app.orchestration.graph.run_strategy_swot_agent", new_callable=AsyncMock, side_effect=RuntimeError("AI Timeout")):
            result = await strategy_swot_node(state)

            assert "agent_statuses" in result
            assert result["agent_statuses"]["strategy_swot"].status == "failed"
            assert "AI Timeout" in result["agent_statuses"]["strategy_swot"].error_summary
            assert len(result["warnings"]) == 1


# ==============================================================================
# 2. Validation & Consistency Agent Tests
# ==============================================================================

class TestValidationAgent:
    """Tests for deterministic checks, semantic audit, and status computation."""

    def test_deterministic_currency_mismatch(self):
        """Verify deterministic validator flags non-INR currency as critical issue."""
        idea = create_sample_idea()
        _, _, financial, _ = create_sample_specialist_outputs()
        financial.currency = "USD"

        issues = perform_deterministic_validation(idea=idea, financial=financial)
        curr_issues = [i for i in issues if i.issue_id == "DET-CURR-01"]
        assert len(curr_issues) == 1
        assert curr_issues[0].severity == "critical"
        assert "USD" in curr_issues[0].description

    def test_deterministic_dollar_sign_detection_in_strategy(self):
        """Verify deterministic validator flags foreign $ symbol in recommendations."""
        idea = create_sample_idea()
        strategy = create_sample_strategy_output()
        strategy.short_term_recommendations.append("Spend $500 on Facebook ads.")

        issues = perform_deterministic_validation(idea=idea, strategy=strategy)
        dollar_issues = [i for i in issues if i.issue_id == "DET-CURR-02"]
        assert len(dollar_issues) == 1
        assert dollar_issues[0].severity == "warning"

    def test_deterministic_budget_mismatch(self):
        """Verify deterministic validator flags budget inconsistency between proposal and financial module."""
        idea = create_sample_idea()
        _, _, financial, _ = create_sample_specialist_outputs()
        financial.initial_budget = 500000.0  # Mismatch: proposal is 150,000

        issues = perform_deterministic_validation(idea=idea, financial=financial)
        budget_issues = [i for i in issues if i.issue_id == "DET-BUDGET-01"]
        assert len(budget_issues) == 1
        assert budget_issues[0].severity == "critical"

    def test_deterministic_unmitigated_critical_risk(self):
        """Verify deterministic validator flags critical/high risks lacking actionable mitigations."""
        idea = create_sample_idea()
        _, _, _, risk = create_sample_specialist_outputs()
        risk.risks[0].mitigation = "None"  # Too short (< 15 chars)

        issues = perform_deterministic_validation(idea=idea, risk=risk)
        risk_issues = [i for i in issues if i.issue_id.startswith("DET-RISK")]
        assert len(risk_issues) == 1
        assert risk_issues[0].severity == "warning"

    def test_deterministic_missing_evidence_notice(self):
        """Verify deterministic validator records info notice when sources list is empty."""
        idea = create_sample_idea()
        issues = perform_deterministic_validation(idea=idea, sources=[])
        evid_issues = [i for i in issues if i.issue_id == "DET-EVID-01"]
        assert len(evid_issues) == 1
        assert evid_issues[0].severity == "info"

    async def test_combined_validation_status_calculation(self):
        """Verify validate_analysis_consistency aggregates deterministic and LLM issues correctly."""
        idea = create_sample_idea()
        market, competitor, financial, risk = create_sample_specialist_outputs()
        strategy = create_sample_strategy_output()

        mock_llm_val = ValidationConsistencyOutput(
            status="passed",
            contradictions_detected=[],
            unsupported_claims=[
                ValidationIssue(
                    issue_id="LLM-UNSUP-01",
                    severity="warning",
                    affected_section="Market",
                    description="Claim of zero habit change friction is unsupported.",
                )
            ],
            missing_evidence_warnings=[],
            reconciliation_notes=[],
        )

        with patch("app.services.validation_agent.run_validation_agent", new_callable=AsyncMock, return_value=mock_llm_val):
            result = await validate_analysis_consistency(
                idea=idea,
                market=market,
                competitor=competitor,
                financial=financial,
                risk=risk,
                strategy=strategy,
                sources=market.sources,
            )

            assert isinstance(result, ValidationConsistencyOutput)
            assert result.status == "passed_with_warnings"
            assert len(result.unsupported_claims) >= 1

    async def test_validation_node_failure_resilience(self):
        """Verify validation_node handles exception gracefully without aborting workflow."""
        idea = create_sample_idea()
        state: WorkflowState = {"business_idea": idea}

        with patch("app.orchestration.graph.validate_analysis_consistency", new_callable=AsyncMock, side_effect=RuntimeError("Validation Error")):
            result = await validation_node(state)

            assert "agent_statuses" in result
            assert result["agent_statuses"]["validation"].status == "failed"
            assert "Validation Error" in result["agent_statuses"]["validation"].error_summary
            assert len(result["warnings"]) == 1


# ==============================================================================
# 3. Bounded Single-Pass Correction Tests
# ==============================================================================

class TestBoundedCorrectionPass:
    """Tests for single-pass correction triggering, reconciliation, and loop bounding."""

    def test_should_correct_trigger_conditions(self):
        """Verify should_correct only triggers when critical issues exist and attempts == 0."""
        # 1. Critical issue present & attempts == 0 -> "correct"
        val_critical = ValidationConsistencyOutput(
            status="failed",
            contradictions_detected=[
                ValidationIssue(
                    issue_id="DET-CURR-01",
                    severity="critical",
                    affected_section="Financial",
                    description="USD used instead of INR.",
                )
            ]
        )
        state_critical: WorkflowState = {"validation": val_critical, "correction_attempts": 0}
        assert should_correct(state_critical) == "correct"

        # 2. Critical issue present BUT attempts == 1 -> "continue" (prevents endless loop)
        state_already_attempted: WorkflowState = {"validation": val_critical, "correction_attempts": 1}
        assert should_correct(state_already_attempted) == "continue"

        # 3. Passed or Warnings only -> "continue"
        val_passed = ValidationConsistencyOutput(status="passed_with_warnings")
        state_passed: WorkflowState = {"validation": val_passed, "correction_attempts": 0}
        assert should_correct(state_passed) == "continue"

    def test_reconcile_contradictions_reconciles_currency_and_notes(self):
        """Verify reconcile_contradictions normalizes currency in recommendations and records notes."""
        idea = create_sample_idea()
        strategy = create_sample_strategy_output()
        strategy.short_term_recommendations = ["Allocate $300 to local micro-influencers."]

        val_output = ValidationConsistencyOutput(
            status="failed",
            contradictions_detected=[
                ValidationIssue(
                    issue_id="DET-CURR-02",
                    severity="critical",
                    affected_section="Strategy",
                    description="Foreign dollar sign found in recommendation.",
                )
            ],
            reconciliation_notes=[],
        )

        reconciled_strat, reconciled_val = reconcile_contradictions(
            idea=idea,
            strategy=strategy,
            validation_output=val_output,
        )

        # Dollar sign reconciled to ₹
        assert "₹300" in reconciled_strat.short_term_recommendations[0]
        assert "$" not in reconciled_strat.short_term_recommendations[0]

        # Note recorded
        assert any("Reconciled currency symbol" in note for note in reconciled_val.reconciliation_notes)

        # Status resolved from failed to passed / passed_with_warnings
        assert reconciled_val.status in {"passed", "passed_with_warnings"}

    async def test_correction_node_increments_attempts(self):
        """Verify correction_node sets correction_attempts to 1."""
        idea = create_sample_idea()
        strategy = create_sample_strategy_output()
        val = ValidationConsistencyOutput(status="failed")

        state: WorkflowState = {
            "business_idea": idea,
            "strategy_swot": strategy,
            "validation": val,
            "correction_attempts": 0,
        }

        res = await correction_node(state)
        assert res["correction_attempts"] == 1


# ==============================================================================
# 4. End-to-End LangGraph Execution with all Six Agents
# ==============================================================================

class TestCompleteGraphStageE:
    """Tests for complete LangGraph multi-agent execution, response aggregation, and state isolation."""

    async def test_complete_workflow_all_six_agents_execute(self):
        """Verify graph executes all 6 agents (4 specialists + Strategy + Validation) and builds final response."""
        idea = create_sample_idea()
        market, competitor, financial, risk = create_sample_specialist_outputs()
        strategy = create_sample_strategy_output()
        validation = ValidationConsistencyOutput(status="passed")

        # Business analysis base response
        base_analysis = BusinessAnalysisResponse(
            business_analysis=BusinessAnalysis(
                summary="Initial summary",
                problem="Initial problem",
                proposed_solution="Initial solution",
                unique_value_proposition="Initial UVP",
                target_customers="Urbanites",
                business_feasibility="High",
                market_potential="Large",
                business_opportunities="Growth",
            ),
            competitors=[Competitor(name="Comp1", description="D", strengths=["S"], weaknesses=["W"])],
            swot=SWOTAnalysis(strengths=["S"], weaknesses=["W"], opportunities=["O"], threats=["T"]),
            risks=[Risk(category="Operational", risk="R", severity="Low", mitigation="M")],
            viability_scores=ViabilityScores(
                market_potential=85.0,
                innovation=75.0,
                competitive_advantage=70.0,
                financial_feasibility=80.0,
                growth_potential=80.0,
                risk_level=30.0,  # 100 - 30 = 70. Total: (85+75+70+80+80+70) / 6 = 460 / 6 = 76.7
                overall_score=76.7,
            ),
            verdict="Moderate Potential",
            recommendations=["Initial rec"],
        )

        with patch("app.orchestration.graph.run_market_research_agent", new_callable=AsyncMock, return_value=market), \
             patch("app.orchestration.graph.run_competitor_analysis_agent", new_callable=AsyncMock, return_value=competitor), \
             patch("app.orchestration.graph.run_financial_feasibility_agent", new_callable=AsyncMock, return_value=financial), \
             patch("app.orchestration.graph.run_risk_assessment_agent", new_callable=AsyncMock, return_value=risk), \
             patch("app.orchestration.graph.run_strategy_swot_agent", new_callable=AsyncMock, return_value=strategy), \
             patch("app.orchestration.graph.run_business_analysis", new_callable=AsyncMock, return_value=base_analysis), \
             patch("app.orchestration.graph.validate_analysis_consistency", new_callable=AsyncMock, return_value=validation), \
             patch("app.orchestration.graph.search_market_evidence", new_callable=AsyncMock, return_value=market.sources), \
             patch("app.orchestration.graph.search_competitor_evidence", new_callable=AsyncMock, return_value=competitor.sources):

            result = await run_business_validation_graph(idea)

            assert isinstance(result, BusinessAnalysisResponse)

            # 1. Verify all agent statuses recorded
            statuses = result.agent_statuses
            assert "market_research" in statuses
            assert "competitor_analysis" in statuses
            assert "financial_feasibility" in statuses
            assert "risk_assessment" in statuses
            assert "strategy_swot" in statuses
            assert "business_analysis" in statuses
            assert "validation" in statuses

            # 2. Verify SWOT harmonized from Strategy agent
            assert "Low asset overhead" in result.swot.strengths
            assert "Manual entry friction for new users" in result.swot.weaknesses

            # 3. Verify refined UVP and problem updated
            assert result.business_analysis.unique_value_proposition == "Zero-waste pantry optimization tailored for Indian households."
            assert result.business_analysis.problem == "Urban households discard significant groceries due to poor meal visibility."

            # 4. Verify recommendations include short/medium and labeled future enhancements
            assert any("Bangalore" in rec for rec in result.recommendations)
            assert any("Potential future enhancement" in rec for rec in result.recommendations)

            # 5. Verify validation summary attached
            assert result.validation_summary is not None
            assert result.validation_summary.status == "passed"

            # 6. Verify financial details attached
            assert result.financial_details is not None
            assert result.financial_details.currency == "INR"
            assert result.financial_details.initial_budget == 150000.0

            # 7. Verify sources aggregated
            assert len(result.sources) >= 2

            # 8. Verify deterministic overall score calculation preserved exactly
            assert result.viability_scores.overall_score == 76.7
            assert result.verdict == "Moderate Potential"

    async def test_state_isolation_between_concurrent_workflows(self):
        """Verify parallel requests maintain isolated states without cross-contamination."""
        idea1 = create_sample_idea()
        idea2 = BusinessIdeaRequest(
            title="CleanEnergy Grid Optimizer",
            description="AI dispatch for solar microgrids.",
            industry="CleanTech",
            target_audience="Grid managers",
            target_market="National",
            business_type="B2B",
            estimated_budget=500000.0,
        )

        resp1 = BusinessAnalysisResponse(
            business_analysis=BusinessAnalysis(
                summary="S1", problem="P1", proposed_solution="Sol1", unique_value_proposition="U1",
                target_customers="T1", business_feasibility="H", market_potential="M", business_opportunities="O"
            ),
            swot=SWOTAnalysis(), viability_scores=ViabilityScores(
                market_potential=80.0, innovation=80.0, competitive_advantage=80.0,
                financial_feasibility=80.0, growth_potential=80.0, risk_level=20.0, overall_score=80.0
            ), verdict="High Potential"
        )
        resp2 = BusinessAnalysisResponse(
            business_analysis=BusinessAnalysis(
                summary="S2", problem="P2", proposed_solution="Sol2", unique_value_proposition="U2",
                target_customers="T2", business_feasibility="H", market_potential="M", business_opportunities="O"
            ),
            swot=SWOTAnalysis(), viability_scores=ViabilityScores(
                market_potential=70.0, innovation=70.0, competitive_advantage=70.0,
                financial_feasibility=70.0, growth_potential=70.0, risk_level=30.0, overall_score=70.0
            ), verdict="Moderate Potential"
        )

        strat1 = create_sample_strategy_output()
        strat2 = create_sample_strategy_output()
        strat2.unique_value_proposition = "Grid optimization UVP"

        with patch("app.orchestration.graph.run_strategy_swot_agent", new_callable=AsyncMock, side_effect=[strat1, strat2]), \
             patch("app.orchestration.graph.run_business_analysis", new_callable=AsyncMock, side_effect=[resp1, resp2]), \
             patch("app.orchestration.graph.run_market_research_agent", new_callable=AsyncMock, return_value=MarketResearchOutput(summary="M")), \
             patch("app.orchestration.graph.run_competitor_analysis_agent", new_callable=AsyncMock, return_value=CompetitorAnalysisOutput()), \
             patch("app.orchestration.graph.run_financial_feasibility_agent", new_callable=AsyncMock, return_value=FinancialFeasibilityOutput(initial_budget=150000.0, currency="INR")), \
             patch("app.orchestration.graph.run_risk_assessment_agent", new_callable=AsyncMock, return_value=RiskAssessmentOutput()), \
             patch("app.orchestration.graph.validate_analysis_consistency", new_callable=AsyncMock, return_value=ValidationConsistencyOutput(status="passed")), \
             patch("app.orchestration.graph.search_market_evidence", new_callable=AsyncMock, return_value=[]), \
             patch("app.orchestration.graph.search_competitor_evidence", new_callable=AsyncMock, return_value=[]):

            res1 = await run_business_validation_graph(idea1)
            res2 = await run_business_validation_graph(idea2)

            assert res1.business_analysis.unique_value_proposition == "Zero-waste pantry optimization tailored for Indian households."
            assert res2.business_analysis.unique_value_proposition == "Grid optimization UVP"
