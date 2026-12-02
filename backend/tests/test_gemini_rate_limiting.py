"""
Unit and integration tests for Gemini Rate Limiting, Concurrency Throttling,
Retry Backoff, and Quota Circuit Breaking in the multi-agent workflow.

Verifies:
  1. Shared limiter singleton across all agent modules
  2. Concurrency throttling and requests-per-minute spacing
  3. HTTP 429 quota handling without rapid repeated retries
  4. Bounded retry backoff and provider retry hint compliance
  5. Quota circuit breaker stopping unnecessary calls
  6. Transient (503) vs Quota (429) vs Non-retryable classification
  7. Preservation of partial specialist results and warnings
  8. Core business analysis failure propagation and safe HTTP 429 API responses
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
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.core.config import settings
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
    StrategySWOTOutput,
    ValidationConsistencyOutput,
)
from app.services.gemini_limiter import (
    GeminiRequestLimiter,
    GeminiQuotaExceededError,
    GeminiServiceUnavailableError,
    gemini_limiter,
)
from app.services.specialist_agents import (
    gemini_limiter as specialist_limiter,
    _execute_agent_with_retry,
    run_market_research_agent,
    run_competitor_analysis_agent,
    run_financial_feasibility_agent,
    run_risk_assessment_agent,
)
from app.services.agent import gemini_limiter as agent_limiter
from app.services.strategy_agent import gemini_limiter as strategy_limiter
from app.orchestration.graph import (
    run_business_validation_graph,
    market_research_node,
    competitor_analysis_node,
    financial_feasibility_node,
    risk_assessment_node,
    strategy_swot_node,
    business_analysis_node,
)
from app.orchestration.state import WorkflowState


def create_sample_idea() -> BusinessIdeaRequest:
    return BusinessIdeaRequest(
        title="QueueLess - Smart Canteen Ordering",
        description="A mobile pre-ordering app for college food courts to eliminate peak lunch lines and wait times.",
        industry="Food and Subscription Services",
        target_audience="College students and university faculty",
        target_market="Metro Campuses",
        business_type="Subscription",
        currency="INR",
        estimated_budget=150000.0,
    )


def create_sample_full_response() -> BusinessAnalysisResponse:
    return BusinessAnalysisResponse(
        business_analysis=BusinessAnalysis(
            summary="QueueLess eliminates campus dining hall congestion.",
            problem="Students waste 25 minutes standing in food court queues.",
            proposed_solution="Mobile order pre-staging with digital pickup tokens.",
            unique_value_proposition="Guaranteed 3-minute counter pickup.",
            target_customers="University students and staff.",
            business_feasibility="Feasible with cloud point-of-sale integrations.",
            market_potential="High demand across major university hubs.",
            business_opportunities="Catering pre-orders and snack vendor kiosks.",
        ),
        competitors=[
            Competitor(
                name="Campus Mess",
                description="Fixed cafeteria dining.",
                strengths=["Low cost"],
                weaknesses=["Long queues, repetitive menu"],
            )
        ],
        swot=SWOTAnalysis(
            strengths=["Zero hardware cost for students", "Fast pickup"],
            weaknesses=["Requires vendor adoption"],
            opportunities=["Expansion to tech parks"],
            threats=["Aggressive third-party delivery apps"],
        ),
        risks=[
            Risk(
                category="Operational",
                risk="Vendor delay in order prep",
                severity="Moderate",
                mitigation="Staged prep notifications 5 minutes prior to class dismissal.",
            )
        ],
        viability_scores=ViabilityScores(
            market_potential=85.0,
            innovation=78.0,
            competitive_advantage=72.0,
            financial_feasibility=80.0,
            growth_potential=82.0,
            risk_level=35.0,
            overall_score=77.0,
        ),
        verdict="Moderate Potential",
        recommendations=["Run a 2-week pilot with 2 campus vendors."],
        currency="INR",
    )


# ==============================================================================
# 1. Shared Limiter Singleton & State Isolation Tests
# ==============================================================================

class TestSharedLimiterArchitecture:
    """Verifies that all application agents utilize the identical singleton limiter instance."""

    def test_shared_limiter_is_process_wide_singleton(self):
        """Confirm that all agent modules import and share the exact same limiter instance."""
        assert gemini_limiter is specialist_limiter
        assert gemini_limiter is agent_limiter
        assert gemini_limiter is strategy_limiter

    def test_limiter_configuration_defaults(self):
        """Confirm conservative default limits suitable for Gemini free tier."""
        limiter = GeminiRequestLimiter()
        assert limiter._max_concurrency >= 1
        assert limiter._requests_per_minute > 0
        assert limiter._min_interval >= 1.0
        assert limiter._max_attempts >= 1
        assert limiter._max_delay >= 10.0

    def test_limiter_reset_clears_circuit_breaker(self):
        """Confirm reset_quota_state clears all tracking metrics and circuit breaker flags."""
        gemini_limiter.mark_quota_exhausted("Test exhaustion")
        assert gemini_limiter.is_quota_exhausted() is True

        gemini_limiter.reset_quota_state()
        assert gemini_limiter.is_quota_exhausted() is False
        assert gemini_limiter.request_count == 0


# ==============================================================================
# 2. Concurrency Throttling & Request Spacing Tests
# ==============================================================================

class TestConcurrencyAndSpacingThrottling:
    """Verifies that concurrent agent requests are serialized and spaced properly."""

    @pytest.fixture(autouse=True)
    def clean_limiter(self):
        gemini_limiter.reset_quota_state()
        yield
        gemini_limiter.reset_quota_state()

    async def test_concurrent_requests_are_serialized_by_semaphore(self):
        """Verify that multiple concurrent agent calls are gated by max_concurrency."""
        limiter = GeminiRequestLimiter(max_concurrency=1, min_request_interval=0.01)

        active_count = 0
        max_seen_active = 0

        async def fake_gemini_call():
            nonlocal active_count, max_seen_active
            active_count += 1
            if active_count > max_seen_active:
                max_seen_active = active_count
            await asyncio.sleep(0.05)
            active_count -= 1
            return "ok"

        # Launch 4 concurrent calls through limiter
        tasks = [
            limiter.execute_callable(fake_gemini_call, agent_name=f"agent_{i}")
            for i in range(4)
        ]
        results = await asyncio.gather(*tasks)

        assert results == ["ok", "ok", "ok", "ok"]
        # Peak active concurrent calls must never exceed max_concurrency (1)
        assert max_seen_active == 1

    async def test_request_spacing_interval_enforced(self):
        """Verify that requests occurring faster than min_request_interval are throttled."""
        limiter = GeminiRequestLimiter(max_concurrency=1, min_request_interval=0.08)

        call_times = []

        async def fake_call():
            call_times.append(asyncio.get_event_loop().time())
            return "done"

        # Execute 3 calls sequentially
        await limiter.execute_callable(fake_call, agent_name="call_1")
        await limiter.execute_callable(fake_call, agent_name="call_2")
        await limiter.execute_callable(fake_call, agent_name="call_3")

        assert len(call_times) == 3
        # Intervals between successive calls must be >= ~0.07s
        diff1 = call_times[1] - call_times[0]
        diff2 = call_times[2] - call_times[1]
        assert diff1 >= 0.065
        assert diff2 >= 0.065


# ==============================================================================
# 3. HTTP 429 Quota Handling (No Rapid Retries & Provider Hints)
# ==============================================================================

class TestQuotaHandlingAndProviderHints:
    """Verifies that quota errors are classified, provider hints respected, and rapid retries prevented."""

    @pytest.fixture(autouse=True)
    def clean_limiter(self):
        gemini_limiter.reset_quota_state()
        yield
        gemini_limiter.reset_quota_state()

    async def test_http_429_does_not_rapidly_retry_without_provider_hint(self):
        """Verify that a 429 error without provider hint raises GeminiQuotaExceededError immediately without retrying."""
        limiter = GeminiRequestLimiter(max_attempts=3, min_request_interval=0.001)

        call_count = 0

        async def failing_quota_call():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("ResourceExhausted: 429 Quota exceeded for metric 'Queries'")

        with pytest.raises(GeminiQuotaExceededError) as exc_info:
            await limiter.execute_callable(failing_quota_call, agent_name="market_research")

        # Must not retry repeatedly! Exactly 1 call was issued
        assert call_count == 1
        assert "quota has been reached" in str(exc_info.value)
        # Quota circuit breaker must be activated
        assert limiter.is_quota_exhausted() is True

    async def test_http_429_respects_provider_retry_hint_once(self):
        """Verify that a 429 with 'retry in Xs' respects the hint for a single bounded retry."""
        limiter = GeminiRequestLimiter(max_attempts=3, min_request_interval=0.001, max_delay=10.0)

        call_count = 0
        sleep_durations = []

        async def quota_call_with_hint():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("429 Resource has been exhausted. Please retry in 2.0s")
            return "recovered"

        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            async def track_sleep(dur):
                sleep_durations.append(dur)

            mock_sleep.side_effect = track_sleep
            res = await limiter.execute_callable(quota_call_with_hint, agent_name="financial", apply_jitter=False)

            assert res == "recovered"
            assert call_count == 2
            # Must have slept the provider's requested 2.0s
            assert any(abs(d - 2.0) < 0.01 for d in sleep_durations)

    async def test_provider_retry_delay_is_bounded_by_max_delay(self):
        """Verify that excessive provider retry hints (e.g. retry in 120s) are not accepted and activate circuit breaker."""
        limiter = GeminiRequestLimiter(max_attempts=2, min_request_interval=0.001, max_delay=15.0)

        call_count = 0

        async def excessive_quota_call():
            nonlocal call_count
            call_count += 1
            raise RuntimeError("429 Resource exhausted. Please retry in 180s")

        with pytest.raises(GeminiQuotaExceededError):
            await limiter.execute_callable(excessive_quota_call, agent_name="competitor")

        # Excessive delay (> max_delay 15s) must not cause a 3-minute sleep; circuit breaker activates immediately
        assert call_count == 1
        assert limiter.is_quota_exhausted() is True


# ==============================================================================
# 4. Quota Circuit Breaker & Error Classification Tests
# ==============================================================================

class TestCircuitBreakerAndClassification:
    """Verifies fast-failing subsequent calls when quota is exhausted and error classification."""

    @pytest.fixture(autouse=True)
    def clean_limiter(self):
        gemini_limiter.reset_quota_state()
        yield
        gemini_limiter.reset_quota_state()

    async def test_circuit_breaker_fast_fails_subsequent_calls_after_quota_exhaustion(self):
        """When quota is tripped, subsequent agent calls must fast-fail without issuing requests."""
        limiter = GeminiRequestLimiter(max_attempts=2, min_request_interval=0.001)

        # Trip circuit breaker
        limiter.mark_quota_exhausted("Exhausted during specialist test")
        assert limiter.is_quota_exhausted() is True

        called = False

        async def should_not_run():
            nonlocal called
            called = True
            return "should not happen"

        with pytest.raises(GeminiQuotaExceededError) as exc_info:
            await limiter.execute_callable(should_not_run, agent_name="downstream_agent")

        # Function was never called
        assert called is False
        assert "quota has been reached" in str(exc_info.value)

    async def test_transient_503_retries_with_exponential_backoff(self):
        """Verify that 503 Service Unavailable triggers exponential backoff and succeeds on retry."""
        limiter = GeminiRequestLimiter(max_attempts=3, base_delay=1.0, min_request_interval=0.001)

        call_count = 0
        sleep_durations = []

        async def transient_call():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("503 Service Unavailable: Model overloaded")
            return "recovered_503"

        with patch("asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            mock_sleep.side_effect = lambda d: sleep_durations.append(d)

            res = await limiter.execute_callable(transient_call, agent_name="agent_503", apply_jitter=False)
            assert res == "recovered_503"
            assert call_count == 2
            # Transient error does NOT trip quota circuit breaker
            assert limiter.is_quota_exhausted() is False
            # Slept base_delay * (2 ** 0) = 1.0
            assert 1.0 in sleep_durations or 1 in sleep_durations

    async def test_transient_503_persisting_raises_service_unavailable(self):
        """Verify that exhausted 503 retries raise GeminiServiceUnavailableError, not QuotaExceeded."""
        limiter = GeminiRequestLimiter(max_attempts=2, base_delay=1.0, min_request_interval=0.001)

        async def always_503():
            raise RuntimeError("503 Backend failure")

        with patch("asyncio.sleep", new_callable=AsyncMock):
            with pytest.raises(GeminiServiceUnavailableError):
                await limiter.execute_callable(always_503, agent_name="agent_503_fail", apply_jitter=False)

        # Quota breaker must NOT be tripped on 503 errors
        assert limiter.is_quota_exhausted() is False

    async def test_non_retryable_auth_error_fails_immediately(self):
        """Verify authentication/client argument errors are never retried."""
        limiter = GeminiRequestLimiter(max_attempts=3, min_request_interval=0.001)

        call_count = 0

        async def auth_error_call():
            nonlocal call_count
            call_count += 1
            raise ValueError("API key expired or invalid argument")

        with pytest.raises(ValueError):
            await limiter.execute_callable(auth_error_call, agent_name="auth_agent")

        assert call_count == 1


# ==============================================================================
# 5. Workflow Partial Failure & Error Propagation Tests
# ==============================================================================

class TestWorkflowPartialFailureAndResilience:
    """Verifies that partial specialist failures are captured with warnings and core failures propagate."""

    @pytest.fixture(autouse=True)
    def clean_limiter(self):
        gemini_limiter.reset_quota_state()
        yield
        gemini_limiter.reset_quota_state()

    async def test_workflow_preserves_partial_specialist_results_when_one_fails(self):
        """Verify graph preserves successful specialist outputs and records failed status when one specialist errors."""
        idea = create_sample_idea()
        mock_analysis = create_sample_full_response()

        mock_market = MarketResearchOutput(
            summary="Strong college canteen demand",
            target_segments=["Students"],
            sources=[SourceReference(title="Campus Dining", url="https://campus.edu/dining")]
        )
        mock_comp = CompetitorAnalysisOutput(
            direct_competitors=[DetailedCompetitor(name="Mess", description="Cafeteria")]
        )
        mock_strat = StrategySWOTOutput(
            swot=SWOTAnalysis(strengths=["Speed"], weaknesses=["Adoption"], opportunities=["Scale"], threats=["Mess"]),
            executive_summary="Summary of strategy",
            refined_problem="Refined problem statement",
            refined_solution="Refined solution statement",
            unique_value_proposition="UVP differentiation",
            primary_target_segment="College students",
            differentiation_strategy="Direct pre-order pickup",
            short_term_recommendations=["Pilot program"],
            medium_term_recommendations=["Campus expansion"],
            future_enhancements=[],
            supporting_evidence_links=[],
        )
        mock_val = ValidationConsistencyOutput(status="passed")

        with patch("app.orchestration.graph.run_market_research_agent", new_callable=AsyncMock, return_value=mock_market), \
             patch("app.orchestration.graph.run_competitor_analysis_agent", new_callable=AsyncMock, return_value=mock_comp), \
             patch("app.orchestration.graph.run_financial_feasibility_agent", side_effect=RuntimeError("Financial calculation error")), \
             patch("app.orchestration.graph.run_risk_assessment_agent", new_callable=AsyncMock, return_value=RiskAssessmentOutput(risks=[])), \
             patch("app.orchestration.graph.run_strategy_swot_agent", new_callable=AsyncMock, return_value=mock_strat), \
             patch("app.orchestration.graph.run_business_analysis", new_callable=AsyncMock, return_value=mock_analysis), \
             patch("app.orchestration.graph.validate_analysis_consistency", new_callable=AsyncMock, return_value=mock_val):

            result = await run_business_validation_graph(idea)

            assert isinstance(result, BusinessAnalysisResponse)
            # Market research completed
            assert result.agent_statuses["market_research"].status == "completed"
            # Financial feasibility recorded failed status
            assert result.agent_statuses["financial_feasibility"].status == "failed"
            assert "Financial calculation error" in (result.agent_statuses["financial_feasibility"].error_summary or "")
            # Core business analysis and deterministic scoring are intact
            assert result.viability_scores.overall_score == 77.0

    async def test_workflow_skips_remaining_specialists_when_quota_exhausted(self):
        """Verify that when quota is exhausted, subsequent specialist nodes skip execution and report quota failure."""
        gemini_limiter.mark_quota_exhausted("Prior quota error")

        state: WorkflowState = {
            "business_idea": create_sample_idea(),
            "quota_exhausted": True,
            "agent_statuses": {},
            "warnings": [],
        }

        # Market research node should skip without calling agent
        mr_result = await market_research_node(state)
        assert mr_result["agent_statuses"]["market_research"].status == "failed"
        assert "quota" in mr_result["agent_statuses"]["market_research"].error_summary.lower()

        # Competitor node should skip
        ca_result = await competitor_analysis_node(state)
        assert ca_result["agent_statuses"]["competitor_analysis"].status == "failed"
        assert "quota" in ca_result["agent_statuses"]["competitor_analysis"].error_summary.lower()

        # Strategy SWOT node should skip
        strat_result = await strategy_swot_node(state)
        assert strat_result["agent_statuses"]["strategy_swot"].status == "failed"

    async def test_core_business_analysis_failure_raises_meaningful_error(self):
        """Verify that core business analysis failure is never suppressed or fabricated."""
        gemini_limiter.mark_quota_exhausted("Quota limit reached")

        state: WorkflowState = {
            "business_idea": create_sample_idea(),
            "quota_exhausted": True,
            "agent_statuses": {},
        }

        # Core business analysis node must raise GeminiQuotaExceededError
        with pytest.raises(GeminiQuotaExceededError) as exc_info:
            await business_analysis_node(state)

        assert "quota has been reached" in str(exc_info.value)


# ==============================================================================
# 6. API Route Error Mapping & Safe 429 Response Tests
# ==============================================================================

class TestApiRouteErrorMapping:
    """Verifies that the /api/analysis/analyze endpoint maps quota exhaustion to HTTP 429."""

    @pytest.fixture(autouse=True)
    def clean_limiter(self):
        gemini_limiter.reset_quota_state()
        yield
        gemini_limiter.reset_quota_state()

    async def test_api_analyze_route_maps_quota_exceeded_to_safe_http_429(self):
        """Verify HTTP 429 is returned with safe user message when quota is exhausted."""
        payload = create_sample_idea().model_dump()

        with patch(
            "app.routes.analysis.run_business_validation_graph",
            side_effect=GeminiQuotaExceededError("Google Gemini API quota has been reached. Please wait a moment before trying again."),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/analysis/analyze", json=payload)

            assert resp.status_code == 429
            detail = resp.json()["detail"]
            assert "rate limit or quota exceeded" in detail
            assert "AI quota has been reached" in detail
            # No credentials or internal trace leaked
            assert "AIzaSy" not in str(resp.json())
            assert "Traceback" not in detail
