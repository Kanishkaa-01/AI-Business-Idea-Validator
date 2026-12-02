"""
Comprehensive test suite for Multi-Currency Support:
1. Currency selection & backend validation (ISO 4217, case-insensitivity, invalid rejection).
2. INR backward compatibility & legacy defaults.
3. Financial calculations in multiple currencies (USD, EUR, GBP, JPY, CAD, AUD, AED, CHF).
4. Strict rejection of combining mismatched currencies without explicit conversion.
5. AI agent prompts and output currency consistency.
6. Validation behavior: ambiguous symbols ($ in USD/CAD/AUD) vs genuine mismatches.
7. Persistence and retrieval through history endpoints.
8. Unchanged deterministic viability scoring formula and thresholds.
"""
import sys
from pathlib import Path
import pytest
from unittest.mock import AsyncMock, patch

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from pydantic import ValidationError

from app.main import app
from app.db.session import Base, get_db
from app.models.db_models import BusinessIdea, BusinessAnalysis
from app.models.schemas import (
    BusinessIdeaRequest,
    BusinessAnalysisResponse,
    FinancialFeasibilityOutput,
    DetailedRisk,
    RiskAssessmentOutput,
    StrategySWOTOutput,
    SWOTAnalysis,
    SUPPORTED_CURRENCIES,
)
from app.services.financial_calculations import (
    get_currency_symbol,
    verify_currency_match,
    calculate_gross_margin,
    calculate_break_even_units,
    calculate_break_even_timeframe_months,
    estimate_runway_months,
    calculate_scenario_projections,
    assess_budget_adequacy,
)
from app.services.specialist_agents import (
    run_financial_feasibility_agent,
    run_risk_assessment_agent,
)
from app.services.strategy_agent import _build_strategy_synthesis_prompt
from app.services.validation_agent import (
    perform_deterministic_validation,
    reconcile_contradictions,
    ValidationConsistencyOutput,
    ValidationIssue,
)
from app.services.scoring import calculate_overall_score, derive_verdict


# ==============================================================================
# 1. Currency Selection & Schema Validation Tests
# ==============================================================================

class TestCurrencySchemaValidation:
    """Tests for ISO 4217 currency validation, defaults, and rejection."""

    def test_default_currency_is_inr(self):
        """Verify new requests without explicit currency default to INR."""
        req = BusinessIdeaRequest(
            title="Local Tiffin Service",
            description="Fresh home-cooked food delivered to campus dormitories daily.",
            industry="FoodTech",
            target_audience="Hostel students",
            target_market="Pune",
            business_type="Subscription",
            estimated_budget=150000.0,
        )
        assert req.currency == "INR"

    def test_supported_currency_codes_accepted(self):
        """Verify common supported ISO 4217 codes are accepted and normalized."""
        sample_codes = ["USD", "EUR", "GBP", "JPY", "CAD", "AUD", "SGD", "AED", "CHF"]
        for code in sample_codes:
            req = BusinessIdeaRequest(
                title="Global SaaS Tool",
                description="Cloud developer tool automating CI/CD pipelines.",
                industry="Productivity",
                target_audience="Software engineers",
                target_market="Global",
                business_type="SaaS",
                estimated_budget=50000.0,
                currency=code,
            )
            assert req.currency == code

    def test_case_insensitive_currency_normalization(self):
        """Verify lowercase currency input is normalized to uppercase ISO code."""
        req = BusinessIdeaRequest(
            title="Clean Energy Hub",
            description="Solar microgrids for rural cooperative agriculture.",
            industry="CleanTech",
            target_audience="Farming cooperatives",
            target_market="California",
            business_type="B2B",
            estimated_budget=100000.0,
            currency="usd",
        )
        assert req.currency == "USD"

        req_eur = BusinessIdeaRequest(
            title="Clean Energy Hub",
            description="Solar microgrids for rural cooperative agriculture.",
            industry="CleanTech",
            target_audience="Farming cooperatives",
            target_market="Germany",
            business_type="B2B",
            estimated_budget=80000.0,
            currency="  eur  ",
        )
        assert req_eur.currency == "EUR"

    def test_unsupported_currency_rejected(self):
        """Verify invalid or unmaintained currency codes raise validation error."""
        with pytest.raises(ValidationError) as exc_info:
            BusinessIdeaRequest(
                title="Invalid Currency Startup",
                description="Testing rejection of fake currency codes in input schema.",
                industry="FinTech",
                target_audience="Crypto users",
                target_market="Global",
                business_type="FinTech",
                estimated_budget=10000.0,
                currency="FAKE_CURR",
            )
        assert "Unsupported currency code 'FAKE_CURR'" in str(exc_info.value)

    def test_maintained_currency_list_contains_core_currencies(self):
        """Verify maintained currency dictionary includes all mandated currencies."""
        required = {"INR", "USD", "EUR", "GBP", "JPY", "CAD", "AUD", "SGD", "AED", "CHF"}
        assert required.issubset(set(SUPPORTED_CURRENCIES.keys()))
        assert len(SUPPORTED_CURRENCIES) >= 25


# ==============================================================================
# 2. Financial Calculations with Multi-Currency Tests
# ==============================================================================

class TestMultiCurrencyFinancialCalculations:
    """Tests for deterministic financial arithmetic with currency tracking and mismatch rejection."""

    def test_currency_symbol_mapping(self):
        """Verify ISO 4217 codes map to conventional symbols."""
        assert get_currency_symbol("INR") == "₹"
        assert get_currency_symbol("USD") == "$"
        assert get_currency_symbol("EUR") == "€"
        assert get_currency_symbol("GBP") == "£"
        assert get_currency_symbol("JPY") == "¥"
        assert get_currency_symbol("CAD") == "CA$"
        assert get_currency_symbol("AUD") == "A$"
        assert get_currency_symbol("AED") == "AED"
        assert get_currency_symbol("CHF") == "CHF"

    def test_verify_currency_match_passes_on_same_currency(self):
        """Verify matching currencies pass without exception."""
        verify_currency_match("USD", "USD")
        verify_currency_match("inr", "INR")
        verify_currency_match(None, "EUR")
        verify_currency_match("GBP", None)

    def test_verify_currency_match_rejects_different_currencies(self):
        """Verify combining different currencies raises ValueError."""
        with pytest.raises(ValueError) as exc:
            verify_currency_match("USD", "EUR")
        assert "Cannot combine amounts with different currencies ('USD' vs 'EUR')" in str(exc.value)

        with pytest.raises(ValueError) as exc2:
            verify_currency_match("INR", "USD")
        assert "Cannot combine amounts with different currencies ('INR' vs 'USD')" in str(exc2.value)

    def test_estimate_runway_rejects_currency_mismatch(self):
        """Verify runway estimation rejects combining budget in USD with burn in EUR."""
        with pytest.raises(ValueError):
            estimate_runway_months(
                initial_budget=50000,
                monthly_burn=5000,
                currency_budget="USD",
                currency_burn="EUR"
            )

    def test_estimate_runway_calculates_correctly_with_same_currency(self):
        """Verify runway estimation succeeds when currencies align."""
        runway = estimate_runway_months(
            initial_budget=50000,
            monthly_burn=5000,
            currency_budget="USD",
            currency_burn="USD"
        )
        assert runway == 10

    def test_calculate_break_even_units_rejects_mismatch(self):
        """Verify break-even calculation rejects combining costs and pricing in different currencies."""
        with pytest.raises(ValueError):
            calculate_break_even_units(
                fixed_costs=10000,
                unit_price=100,
                unit_variable_cost=40,
                currency_fixed="USD",
                currency_price="INR"
            )

    def test_scenario_projections_respects_currency(self):
        """Verify scenario projections format profits with currency symbol and preserve code."""
        # USD
        sc_usd = calculate_scenario_projections(10000, 4000, currency="USD")
        assert sc_usd["currency"] == "USD"
        assert "$" in sc_usd["scenarios"]["base_case"]["formatted_profit"]

        # EUR
        sc_eur = calculate_scenario_projections(10000, 4000, currency="EUR")
        assert sc_eur["currency"] == "EUR"
        assert "€" in sc_eur["scenarios"]["base_case"]["formatted_profit"]

        # JPY
        sc_jpy = calculate_scenario_projections(1000000, 400000, currency="JPY")
        assert sc_jpy["currency"] == "JPY"
        assert "¥" in sc_jpy["scenarios"]["base_case"]["formatted_profit"]

    def test_assess_budget_adequacy_preserves_currency(self):
        """Verify budget adequacy text accurately formats with selected currency."""
        adequacy_usd = assess_budget_adequacy(initial_budget=100000, estimated_startup_costs=50000, currency="USD")
        assert "$100,000" in adequacy_usd
        assert "$50,000" in adequacy_usd
        assert "Strong" in adequacy_usd

        adequacy_eur = assess_budget_adequacy(initial_budget=30000, estimated_startup_costs=45000, currency="EUR")
        assert "€30,000" in adequacy_eur
        assert "Constrained" in adequacy_eur


# ==============================================================================
# 3. Agent Prompts & Selected Currency Consistency Tests
# ==============================================================================

class TestAgentCurrencyConsistency:
    """Tests ensuring agent prompts and outputs respect the selected currency."""

    def test_strategy_prompt_formats_budget_with_selected_currency(self):
        """Verify strategy synthesis prompt formats budget using chosen currency."""
        # USD
        idea_usd = BusinessIdeaRequest(
            title="Global AI Assistant",
            description="Specialized AI agent platform for customer success teams.",
            industry="AI SaaS",
            target_audience="Enterprises",
            target_market="North America",
            business_type="SaaS",
            estimated_budget=75000.0,
            currency="USD",
        )
        prompt_usd = _build_strategy_synthesis_prompt(idea_usd)
        assert "$75,000" in prompt_usd
        assert "USD 75,000" in prompt_usd

        # EUR
        idea_eur = BusinessIdeaRequest(
            title="European Mobility Hub",
            description="Shared electric bike rentals across secondary European college towns.",
            industry="Transportation",
            target_audience="Students",
            target_market="Europe",
            business_type="B2C",
            estimated_budget=120000.0,
            currency="EUR",
        )
        prompt_eur = _build_strategy_synthesis_prompt(idea_eur)
        assert "€120,000" in prompt_eur
        assert "EUR 120,000" in prompt_eur

    @pytest.mark.asyncio
    async def test_financial_feasibility_agent_enforces_selected_currency(self):
        """Verify financial feasibility agent preserves selected currency (USD)."""
        idea_usd = BusinessIdeaRequest(
            title="AI Code Reviewer",
            description="Automated code security scanning for developer teams.",
            industry="Developer Tools",
            target_audience="Software developers",
            target_market="Global",
            business_type="SaaS",
            estimated_budget=25000.0,
            currency="USD",
        )

        mock_output = FinancialFeasibilityOutput(
            currency="USD",
            initial_budget=25000.0,
            budget_adequacy="Adequate for 6 months development.",
            revenue_streams=["$29/dev/month tier"],
            pricing_assumptions=["$29 per developer monthly"],
            startup_costs_estimate=10000.0,
            recurring_monthly_costs_estimate=2500.0,
            gross_margin_estimate=80.0,
        )

        with patch("app.services.specialist_agents._execute_agent_with_retry", new_callable=AsyncMock, return_value=mock_output):
            result = await run_financial_feasibility_agent(idea_usd)
            assert result.currency == "USD"
            assert result.initial_budget == 25000.0
            assert "$25,000" in result.budget_adequacy


# ==============================================================================
# 4. Validation & Reconciliation Multi-Currency Behavior Tests
# ==============================================================================

class TestValidationMultiCurrencyBehavior:
    """Tests ensuring validation does not flag valid currency symbols and catches genuine mismatches."""

    def test_dollar_sign_not_flagged_when_currency_is_usd(self):
        """Verify $ in strategy recommendations is NOT flagged as an error when currency is USD."""
        idea_usd = BusinessIdeaRequest(
            title="US E-Commerce Brand",
            description="D2C organic coffee delivered freshly roasted to remote workers.",
            industry="E-Commerce",
            target_audience="Remote workers",
            target_market="USA",
            business_type="E-Commerce",
            estimated_budget=30000.0,
            currency="USD",
        )

        strategy = StrategySWOTOutput(
            swot=SWOTAnalysis(
                strengths=["High quality single-origin beans"],
                weaknesses=["High initial customer acquisition cost"],
                opportunities=["Subscription box expansion"],
                threats=["Rising green coffee bean tariffs"],
            ),
            executive_summary="Direct-to-consumer specialty coffee brand.",
            refined_problem="Remote workers lack fresh artisanal coffee at home.",
            refined_solution="Scheduled fresh delivery subscription.",
            unique_value_proposition="Roasted on demand within 24 hours of dispatch.",
            primary_target_segment="Home office professionals.",
            differentiation_strategy="Roast-on-demand freshness guarantee.",
            short_term_recommendations=["Spend $500 on Instagram ads to test product messaging."],
        )

        issues = perform_deterministic_validation(idea=idea_usd, strategy=strategy)
        # Should NOT flag $ when currency is USD
        dollar_issues = [i for i in issues if i.issue_id == "DET-CURR-02"]
        assert len(dollar_issues) == 0

    def test_dollar_sign_not_flagged_when_currency_is_cad(self):
        """Verify $ in recommendations is NOT flagged when currency is CAD."""
        idea_cad = BusinessIdeaRequest(
            title="Canadian Maple Treats",
            description="Artisanal confectionery for seasonal gifting across Ontario.",
            industry="Food & Retail",
            target_audience="Corporate gifting",
            target_market="Canada",
            business_type="B2B",
            estimated_budget=40000.0,
            currency="CAD",
        )
        strategy = StrategySWOTOutput(
            swot=SWOTAnalysis(strengths=["Local"], weaknesses=["Seasonal"], opportunities=["Online"], threats=["Cost"]),
            executive_summary="Maple gifting.",
            refined_problem="Corporate gifts lack artisanal Canadian touch.",
            refined_solution="Curated maple boxes.",
            unique_value_proposition="Pure grade-A Ontario maple.",
            primary_target_segment="Toronto law firms.",
            differentiation_strategy="Bespoke branded packaging.",
            short_term_recommendations=["Allocate $1,000 to holiday corporate catalog printing."],
        )
        issues = perform_deterministic_validation(idea=idea_cad, strategy=strategy)
        assert len([i for i in issues if i.issue_id == "DET-CURR-02"]) == 0

    def test_foreign_symbol_flagged_when_currency_is_usd(self):
        """Verify foreign symbol (e.g. ₹ or €) IS flagged when currency is USD."""
        idea_usd = BusinessIdeaRequest(
            title="US SaaS",
            description="Testing foreign symbol detection in USD mode.",
            industry="SaaS",
            target_audience="Businesses",
            target_market="US",
            business_type="SaaS",
            estimated_budget=50000.0,
            currency="USD",
        )
        strategy = StrategySWOTOutput(
            swot=SWOTAnalysis(strengths=["Fast"], weaknesses=["None"], opportunities=["All"], threats=["None"]),
            executive_summary="US SaaS overview.",
            refined_problem="Problem statement.",
            refined_solution="Solution statement.",
            unique_value_proposition="UVP statement.",
            primary_target_segment="Target segment.",
            differentiation_strategy="Differentiation strategy.",
            short_term_recommendations=["Allocate ₹50,000 for offshore engineering support."],
        )
        issues = perform_deterministic_validation(idea=idea_usd, strategy=strategy)
        foreign_issues = [i for i in issues if i.issue_id == "DET-CURR-02"]
        assert len(foreign_issues) == 1
        assert foreign_issues[0].severity == "warning"

    def test_currency_mismatch_detected_between_idea_and_financial(self):
        """Verify critical contradiction flagged when financial module currency differs from idea currency."""
        idea_eur = BusinessIdeaRequest(
            title="Euro Tech Platform",
            description="European enterprise compliance tracking application.",
            industry="RegTech",
            target_audience="Compliance officers",
            target_market="European Union",
            business_type="B2B",
            estimated_budget=60000.0,
            currency="EUR",
        )
        financial_mismatch = FinancialFeasibilityOutput(
            currency="USD",  # Mismatch: idea is EUR
            initial_budget=60000.0,
            budget_adequacy="Adequate",
        )
        issues = perform_deterministic_validation(idea=idea_eur, financial=financial_mismatch)
        curr_issues = [i for i in issues if i.issue_id == "DET-CURR-01"]
        assert len(curr_issues) == 1
        assert curr_issues[0].severity == "critical"
        assert "EUR" in curr_issues[0].description


# ==============================================================================
# 5. History Persistence and Retrieval with Multi-Currency Tests
# ==============================================================================

class TestHistoryPersistenceMultiCurrency:
    """Tests for database persistence, retrieval, and legacy backward compatibility."""

    @pytest.fixture
    def test_db(self):
        """Creates an isolated in-memory SQLite database for testing persistence."""
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
            Base.metadata.drop_all(bind=engine)

    def test_persist_and_retrieve_usd_analysis_in_history(self, test_db):
        """Verify an analysis with USD currency stores and retrieves properly."""
        def override_get_db():
            yield test_db

        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)

        try:
            # Create idea and analysis in DB with currency USD
            db_idea = BusinessIdea(
                title="Silicon Valley Startup",
                description="AI-driven sales intelligence for enterprise reps.",
                industry="Enterprise AI",
                target_audience="VP of Sales",
                target_market="North America",
                business_type="B2B SaaS",
                estimated_budget=150000.0,
            )
            test_db.add(db_idea)
            test_db.flush()

            analysis_payload = {
                "business_analysis": {
                    "summary": "AI sales intelligence copilot.",
                    "problem": "Sales reps waste 40% of time prospecting manually.",
                    "proposed_solution": "Real-time AI prospect research and scoring.",
                    "unique_value_proposition": "Automated prospect briefings before every pitch.",
                    "target_customers": "Tech sales teams.",
                    "business_feasibility": "High technical feasibility via LLM APIs.",
                    "market_potential": "Huge enterprise software spend.",
                    "business_opportunities": "CRM app marketplace extensions."
                },
                "competitors": [],
                "swot": {"strengths": ["Fast"], "weaknesses": ["None"], "opportunities": ["Huge"], "threats": ["Big tech"]},
                "risks": [],
                "viability_scores": {
                    "market_potential": 85.0,
                    "innovation": 80.0,
                    "competitive_advantage": 75.0,
                    "financial_feasibility": 82.0,
                    "growth_potential": 88.0,
                    "risk_level": 30.0,
                    "overall_score": 82.0
                },
                "verdict": "High Potential",
                "recommendations": ["Build pilot MVP"],
                "currency": "USD",
                "financial_details": {
                    "currency": "USD",
                    "initial_budget": 150000.0,
                    "budget_adequacy": "Strong: covers initial development."
                }
            }

            db_analysis = BusinessAnalysis(
                business_idea_id=db_idea.id,
                verdict="High Potential",
                overall_score=82.0,
                analysis_data=analysis_payload
            )
            test_db.add(db_analysis)
            test_db.commit()

            # 1. Test GET /api/history returns currency
            hist_res = client.get("/api/history")
            assert hist_res.status_code == 200
            items = hist_res.json()
            assert len(items) == 1
            assert items[0]["currency"] == "USD"
            assert items[0]["overall_score"] == 82.0

            # 2. Test GET /api/history/{id} returns currency in root, financial_details, and idea
            detail_res = client.get(f"/api/history/{db_analysis.id}")
            assert detail_res.status_code == 200
            detail = detail_res.json()
            assert detail["currency"] == "USD"
            assert detail["financial_details"]["currency"] == "USD"
            assert detail["idea"]["currency"] == "USD"

        finally:
            app.dependency_overrides.clear()

    def test_legacy_record_without_currency_defaults_to_inr(self, test_db):
        """Verify legacy record lacking explicit currency field retrieves safely as INR."""
        def override_get_db():
            yield test_db

        app.dependency_overrides[get_db] = override_get_db
        client = TestClient(app)

        try:
            db_idea = BusinessIdea(
                title="Legacy Campus Idea",
                description="Legacy business idea stored before multi-currency migration.",
                industry="Education",
                target_audience="Students",
                target_market="Bangalore",
                business_type="B2C",
                estimated_budget=100000.0,
            )
            test_db.add(db_idea)
            test_db.flush()

            # Legacy analysis data WITHOUT currency key
            legacy_payload = {
                "business_analysis": {
                    "summary": "Legacy summary.",
                    "problem": "Legacy problem.",
                    "proposed_solution": "Legacy solution.",
                    "unique_value_proposition": "Legacy UVP.",
                    "target_customers": "Legacy target.",
                    "business_feasibility": "Feasible.",
                    "market_potential": "High.",
                    "business_opportunities": "Many."
                },
                "competitors": [],
                "swot": {"strengths": ["A"], "weaknesses": ["B"], "opportunities": ["C"], "threats": ["D"]},
                "risks": [],
                "viability_scores": {
                    "market_potential": 70.0,
                    "innovation": 70.0,
                    "competitive_advantage": 70.0,
                    "financial_feasibility": 70.0,
                    "growth_potential": 70.0,
                    "risk_level": 40.0,
                    "overall_score": 70.0
                },
                "verdict": "Moderate Potential",
                "recommendations": ["Step 1"]
            }

            db_analysis = BusinessAnalysis(
                business_idea_id=db_idea.id,
                verdict="Moderate Potential",
                overall_score=70.0,
                analysis_data=legacy_payload
            )
            test_db.add(db_analysis)
            test_db.commit()

            # GET /api/history
            hist_res = client.get("/api/history")
            assert hist_res.status_code == 200
            assert hist_res.json()[0]["currency"] == "INR"

            # GET /api/history/{id}
            detail_res = client.get(f"/api/history/{db_analysis.id}")
            assert detail_res.status_code == 200
            detail = detail_res.json()
            assert detail["currency"] == "INR"
            assert detail["idea"]["currency"] == "INR"

        finally:
            app.dependency_overrides.clear()


# ==============================================================================
# 6. Scoring Invariance Across Currencies
# ==============================================================================

class TestScoringInvarianceAcrossCurrencies:
    """Verify that deterministic viability scoring is completely invariant to currency choice."""

    def test_overall_score_calculation_unchanged_across_currencies(self):
        """Scoring formula: equal-weighted average of 5 direct factors + inverted risk (100 - risk_level)."""
        score = calculate_overall_score(
            market_potential=85.0,
            innovation=78.0,
            competitive_advantage=70.0,
            financial_feasibility=88.0,
            growth_potential=82.0,
            risk_level=35.0,
        )
        # Expected: (85 + 78 + 70 + 88 + 82 + (100 - 35)) / 6.0 = 468.0 / 6.0 = 78.0
        assert score == 78.0
        verdict = derive_verdict(score)
        assert verdict == "Moderate Potential"

    def test_verdict_thresholds_strictly_preserved(self):
        """Verify verdict boundaries are unchanged."""
        assert derive_verdict(80.0) == "High Potential"
        assert derive_verdict(79.9) == "Moderate Potential"
        assert derive_verdict(65.0) == "Moderate Potential"
        assert derive_verdict(64.9) == "Needs Improvement"
        assert derive_verdict(50.0) == "Needs Improvement"
        assert derive_verdict(49.9) == "Low Potential"
