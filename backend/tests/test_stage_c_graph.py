"""
Unit and integration tests for Stage C: First Working LangGraph.
"""
import sys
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
)
from app.orchestration.graph import (
    create_workflow_graph,
    compiled_workflow,
    run_business_validation_graph,
    initialize_node,
    scoring_node,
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
            problem="Food waste in households.",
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
            market_potential=88.0,
            innovation=72.0,
            competitive_advantage=66.0,
            financial_feasibility=84.0,
            growth_potential=80.0,
            risk_level=36.0,  # Inverted contribution: 100 - 36 = 64.0 -> Total: 454 / 6 = 75.7
            overall_score=75.7,
        ),
        verdict="Moderate Potential",
        recommendations=["Launch beta with 50 local users."]
    )


class TestStageCLangGraph:
    """Test suite for LangGraph construction, execution, and state isolation."""

    @pytest.fixture(autouse=True)
    def mock_stage_d_and_e_agents(self):
        from app.models.schemas import (
            MarketResearchOutput,
            CompetitorAnalysisOutput,
            FinancialFeasibilityOutput,
            RiskAssessmentOutput,
            StrategySWOTOutput,
            ValidationConsistencyOutput,
        )
        mock_m = MarketResearchOutput(summary="Mkt", target_segments=["A"], limitations=[])
        mock_c = CompetitorAnalysisOutput(landscape_summary="Comp")
        mock_f = FinancialFeasibilityOutput(initial_budget=150000.0, currency="INR")
        mock_r = RiskAssessmentOutput(overall_risk_summary="Risk", suggested_risk_level=40.0)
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

        with patch("app.orchestration.graph.run_market_research_agent", new_callable=AsyncMock, return_value=mock_m), \
             patch("app.orchestration.graph.run_competitor_analysis_agent", new_callable=AsyncMock, return_value=mock_c), \
             patch("app.orchestration.graph.run_financial_feasibility_agent", new_callable=AsyncMock, return_value=mock_f), \
             patch("app.orchestration.graph.run_risk_assessment_agent", new_callable=AsyncMock, return_value=mock_r), \
             patch("app.orchestration.graph.run_strategy_swot_agent", new_callable=AsyncMock, return_value=mock_strat), \
             patch("app.orchestration.graph.validate_analysis_consistency", new_callable=AsyncMock, return_value=mock_val), \
             patch("app.orchestration.graph.search_market_evidence", new_callable=AsyncMock, return_value=[]), \
             patch("app.orchestration.graph.search_competitor_evidence", new_callable=AsyncMock, return_value=[]):
            yield

    def test_graph_construction_and_compilation(self):
        """1. Verify StateGraph nodes, edges, and successful compilation."""
        graph = create_workflow_graph()
        assert graph is not None

        nodes = graph.nodes
        assert "initialize" in nodes
        assert "business_analysis" in nodes
        assert "scoring" in nodes
        assert "finalize" in nodes

        assert compiled_workflow is not None

    async def test_successful_graph_execution_with_mocked_agent(self):
        """2. Verify successful graph execution with mocked PydanticAI agent."""
        idea = create_sample_idea()
        mock_response = create_sample_analysis_response()

        with patch(
            "app.orchestration.graph.run_business_analysis",
            new_callable=AsyncMock,
            return_value=mock_response
        ) as mock_agent:
            result = await run_business_validation_graph(idea)

            mock_agent.assert_called_once_with(idea)
            assert isinstance(result, BusinessAnalysisResponse)
            assert result.business_analysis.summary == "EcoBite provides zero-waste meal recipes."
            assert result.verdict == "Moderate Potential"
            assert result.viability_scores.overall_score == 75.7

            assert "business_analysis" in result.agent_statuses
            assert result.agent_statuses["business_analysis"].status == "completed"
            assert result.agent_statuses["business_analysis"].duration_seconds is not None

    async def test_deterministic_scoring_integration_in_graph(self):
        """3. Verify scoring node deterministically calculates score and overrides any hallucinated values."""
        sample_resp = create_sample_analysis_response()
        sample_resp.viability_scores.overall_score = 99.9
        sample_resp.verdict = "High Potential"

        state: WorkflowState = {
            "final_response": sample_resp,
            "viability_scores": sample_resp.viability_scores,
        }

        update = await scoring_node(state)

        # Expected score: (88 + 72 + 66 + 84 + 80 + (100 - 36)) / 6 = 454 / 6 = 75.7
        assert update["final_response"].viability_scores.overall_score == 75.7
        assert update["final_response"].verdict == "Moderate Potential"
        assert update["viability_scores"].overall_score == 75.7

    def test_preservation_of_existing_analysis_response_structure(self):
        """4. Verify BusinessAnalysisResponse preserves all existing fields."""
        resp = create_sample_analysis_response()
        d = resp.model_dump()

        expected_keys = {
            "business_analysis",
            "competitors",
            "swot",
            "risks",
            "viability_scores",
            "verdict",
            "recommendations",
            "sources",
            "agent_statuses",
            "validation_summary",
            "financial_details",
            "analysis_id",
        }
        assert expected_keys.issubset(set(d.keys()))

    async def test_propagation_of_agent_failures(self):
        """5. Verify agent exceptions propagate properly through the graph."""
        idea = create_sample_idea()

        with patch(
            "app.orchestration.graph.run_business_analysis",
            new_callable=AsyncMock,
            side_effect=ValueError("GEMINI_API_KEY is not configured or contains placeholder text.")
        ):
            with pytest.raises(ValueError) as exc_info:
                await run_business_validation_graph(idea)

            assert "GEMINI_API_KEY is not configured" in str(exc_info.value)

    async def test_state_isolation_between_executions(self):
        """6. Verify separate executions receive isolated states without cross-talk."""
        idea1 = create_sample_idea()
        idea2 = BusinessIdeaRequest(
            title="Second Startup Project",
            description="A second separate business concept for checking graph state isolation.",
            industry="EdTech",
            target_audience="Teachers",
            target_market="National",
            business_type="SaaS",
            estimated_budget=200000.0,
        )

        resp1 = create_sample_analysis_response()
        resp2 = create_sample_analysis_response()
        resp2.business_analysis.summary = "Second startup summary"

        with patch(
            "app.orchestration.graph.run_business_analysis",
            new_callable=AsyncMock,
            side_effect=[resp1, resp2]
        ):
            res1 = await run_business_validation_graph(idea1)
            res2 = await run_business_validation_graph(idea2)

            assert res1.business_analysis.summary == "EcoBite provides zero-waste meal recipes."
            assert res2.business_analysis.summary == "Second startup summary"

    async def test_initialize_node_generates_unique_execution_ids(self):
        """Verify initialize_node sets unique execution identifiers and running status."""
        idea = create_sample_idea()
        state1: WorkflowState = {"business_idea": idea}
        state2: WorkflowState = {"business_idea": idea}

        res1 = await initialize_node(state1)
        res2 = await initialize_node(state2)

        assert res1["execution_id"] != res2["execution_id"]
        assert res1["workflow_status"] == "running"
        assert "business_analysis" in res1["agent_statuses"]


class TestAnalysisEndpointWithGraph:
    """Verifies that POST /api/analysis/analyze routes through LangGraph while maintaining contract."""

    async def test_analysis_endpoint_integration(self):
        """Verify POST /api/analysis/analyze executes graph and commits to database."""
        from httpx import AsyncClient, ASGITransport
        from app.main import app
        from app.db.session import get_db

        mock_response = create_sample_analysis_response()
        mock_db = MagicMock()
        staged_items = []

        def fake_add(item):
            staged_items.append(item)

        def fake_flush():
            for item in staged_items:
                if getattr(item, "id", None) is None:
                    item.id = 101

        def fake_refresh(instance):
            if getattr(instance, "id", None) is None:
                instance.id = 42

        mock_db.add.side_effect = fake_add
        mock_db.flush.side_effect = fake_flush
        mock_db.refresh.side_effect = fake_refresh

        def override_get_db():
            yield mock_db

        app.dependency_overrides[get_db] = override_get_db

        try:
            with patch("app.db.init_db.init_db", return_value=True):
                with patch(
                    "app.routes.analysis.run_business_validation_graph",
                    new_callable=AsyncMock,
                    return_value=mock_response
                ) as mock_graph:
                    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                        payload = {
                            "title": "EcoBite - Smart Meal Planner",
                            "description": "An AI-driven mobile app that analyzes leftover ingredients to generate zero-waste recipe schedules.",
                            "industry": "FoodTech",
                            "target_audience": "Urban professionals",
                            "target_market": "Metro Cities",
                            "business_type": "Subscription",
                            "estimated_budget": 150000.0,
                        }
                        response = await client.post("/api/analysis/analyze", json=payload)

                        assert response.status_code == 200
                        mock_graph.assert_called_once()

                        data = response.json()
                        assert data["analysis_id"] == 42
                        assert data["verdict"] == "Moderate Potential"
                        assert data["viability_scores"]["overall_score"] == 75.7
                        assert "business_analysis" in data
                        assert "competitors" in data
                        assert "swot" in data
                        assert "risks" in data
                        assert "recommendations" in data

                        # Verify database was called to commit
                        mock_db.commit.assert_called_once()

        finally:
            app.dependency_overrides.clear()
