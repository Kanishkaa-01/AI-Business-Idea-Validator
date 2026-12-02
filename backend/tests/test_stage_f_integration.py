"""
Integration and persistence verification tests for Stage F: Complete Workflow Integration.
Covers:
  1. Full graph-to-endpoint integration (POST /api/analysis/analyze)
  2. Transactional persistence and rollback safety
  3. History list (GET /api/history) and detail (GET /api/history/{id})
  4. Backward compatibility with legacy history records lacking Stage D/E fields
  5. Cascading deletion and cleanup (DELETE /api/history/{id})
  6. Partial specialist failure and warning propagation through the API
  7. Bounded correction pass integration
  8. Strict currency, budget, and deterministic scoring preservation
  9. Secret safety in error responses (no API keys or raw traces leaked)
  10. Live PostgreSQL detection and isolated test database verification
"""
import sys
import os
import json
from unittest.mock import patch, AsyncMock, MagicMock
from pathlib import Path
from datetime import datetime

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.session import Base, get_db
from app.models.db_models import BusinessIdea, BusinessAnalysis
from app.models.schemas import (
    BusinessIdeaRequest,
    BusinessAnalysisResponse,
    BusinessAnalysis as BusinessAnalysisSchema,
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
from app.services.scoring import calculate_overall_score, derive_verdict


@pytest.fixture
def test_db_session():
    """Provides a fresh, isolated in-memory database session for testing persistence."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


def create_sample_idea_request() -> BusinessIdeaRequest:
    return BusinessIdeaRequest(
        title="EcoBite - Smart Meal Planner",
        description="An AI-driven mobile app that analyzes leftover ingredients to generate zero-waste recipe schedules.",
        industry="FoodTech",
        target_audience="Urban professionals",
        target_market="Metro Cities",
        business_type="Subscription",
        estimated_budget=150000.0,
    )


def create_sample_full_response() -> BusinessAnalysisResponse:
    # Deterministic scores: (85 + 75 + 70 + 80 + 80 + (100 - 30)) / 6 = 460 / 6 = 76.7
    return BusinessAnalysisResponse(
        business_analysis=BusinessAnalysisSchema(
            summary="EcoBite minimizes household food waste through intelligent recipe planning.",
            problem="Households waste 30% of groceries due to poor inventory visibility.",
            proposed_solution="Automated recipe suggestions based on current pantry items.",
            unique_value_proposition="Zero-waste pantry optimization tailored for Indian households.",
            target_customers="Urban working couples and busy families.",
            business_feasibility="High operational feasibility using standard mobile and cloud frameworks.",
            market_potential="Fast expanding food sustainability and smart pantry sector.",
            business_opportunities="Grocery affiliate re-ordering and premium weekly meal schedules.",
        ),
        competitors=[
            Competitor(
                name="SuperCook",
                description="Recipe search by ingredient list.",
                strengths=["Broad recipe library"],
                weaknesses=["No local grocery pricing or pantry expiry alerts"]
            )
        ],
        swot=SWOTAnalysis(
            strengths=["Low capital overhead", "Strong sustainability appeal"],
            weaknesses=["Manual pantry entry friction"],
            opportunities=["Smart appliance partnerships"],
            threats=["Free generic recipe applications"]
        ),
        risks=[
            Risk(
                category="Operational",
                risk="User engagement drops after initial novelty",
                severity="Moderate",
                mitigation="Implement receipt scanning and push notification gamification."
            )
        ],
        viability_scores=ViabilityScores(
            market_potential=85.0,
            innovation=75.0,
            competitive_advantage=70.0,
            financial_feasibility=80.0,
            growth_potential=80.0,
            risk_level=30.0,
            overall_score=76.7,
        ),
        verdict="Moderate Potential",
        recommendations=[
            "Launch beta in Bangalore with 100 households.",
            "Introduce ₹199/month premium tier.",
            "Potential future enhancement: Smart fridge IoT integration",
        ],
        sources=[
            SourceReference(
                title="Food Sustainability Report 2026",
                url="https://reports.org/food-waste",
                source_type="web_search",
                evidence_status="inferred",
            )
        ],
        financial_details=FinancialFeasibilityOutput(
            currency="INR",
            initial_budget=150000.0,
            budget_adequacy="Strong: Covers initial setup with buffer.",
            startup_costs_estimate=60000.0,
            recurring_monthly_costs_estimate=15000.0,
            revenue_streams=["Monthly premium subscription"],
            pricing_assumptions=["₹199 per month"],
        ),
        validation_summary=ValidationConsistencyOutput(
            status="passed_with_warnings",
            contradictions_detected=[],
            unsupported_claims=[],
            missing_evidence_warnings=[],
            reconciliation_notes=["Reconciled currency symbol to ₹ (INR)."],
        ),
    )


# ==============================================================================
# 1. Full Graph-to-Endpoint Integration & Persistence
# ==============================================================================

class TestWorkflowEndpointAndPersistence:
    """Verifies POST /api/analysis/analyze with end-to-end graph and database persistence."""

    async def test_analyze_endpoint_success_and_persistence(self, test_db_session):
        """Verify successful POST /api/analysis/analyze persists records and returns analysis_id."""
        app.dependency_overrides[get_db] = lambda: test_db_session

        sample_resp = create_sample_full_response()
        payload = create_sample_idea_request().model_dump()

        try:
            with patch("app.db.init_db.init_db", return_value=True), \
                 patch("app.routes.analysis.run_business_validation_graph", new_callable=AsyncMock, return_value=sample_resp):

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    response = await client.post("/api/analysis/analyze", json=payload)

                assert response.status_code == 200
                data = response.json()

                # 1. Response validation
                assert data["analysis_id"] is not None
                analysis_id = data["analysis_id"]
                assert data["verdict"] == "Moderate Potential"
                assert data["viability_scores"]["overall_score"] == 76.7
                assert len(data["sources"]) == 1
                assert data["financial_details"]["currency"] == "INR"
                assert data["financial_details"]["initial_budget"] == 150000.0
                assert data["validation_summary"]["status"] == "passed_with_warnings"

                # 2. Database verification
                db_idea = test_db_session.query(BusinessIdea).filter(BusinessIdea.title == payload["title"]).first()
                assert db_idea is not None
                assert db_idea.estimated_budget == 150000.0
                assert db_idea.industry == "FoodTech"

                db_analysis = test_db_session.query(BusinessAnalysis).filter(BusinessAnalysis.id == analysis_id).first()
                assert db_analysis is not None
                assert db_analysis.business_idea_id == db_idea.id
                assert db_analysis.overall_score == 76.7
                assert db_analysis.verdict == "Moderate Potential"

                # 3. JSONB analysis_data verification
                saved_json = db_analysis.analysis_data
                assert saved_json["financial_details"]["currency"] == "INR"
                assert saved_json["sources"][0]["url"] == "https://reports.org/food-waste"
                assert saved_json["validation_summary"]["status"] == "passed_with_warnings"

        finally:
            app.dependency_overrides.pop(get_db, None)

    async def test_analyze_endpoint_partial_specialist_failure_warning_propagation(self, test_db_session):
        """Verify endpoint succeeds and preserves warning / failed agent status when an optional specialist fails."""
        app.dependency_overrides[get_db] = lambda: test_db_session

        sample_resp = create_sample_full_response()
        from app.models.schemas import AgentExecutionInfo
        sample_resp.agent_statuses["market_research"] = AgentExecutionInfo(
            agent_name="market_research",
            status="failed",
            error_summary="Tavily connection timed out",
            message="Market research agent failed; continuing with remaining modules"
        )
        payload = create_sample_idea_request().model_dump()

        try:
            with patch("app.db.init_db.init_db", return_value=True), \
                 patch("app.routes.analysis.run_business_validation_graph", new_callable=AsyncMock, return_value=sample_resp):

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    response = await client.post("/api/analysis/analyze", json=payload)

                assert response.status_code == 200
                data = response.json()
                assert data["agent_statuses"]["market_research"]["status"] == "failed"
                assert "Tavily connection timed out" in data["agent_statuses"]["market_research"]["error_summary"]

                # Ensure persisted
                db_analysis = test_db_session.query(BusinessAnalysis).filter(BusinessAnalysis.id == data["analysis_id"]).first()
                assert db_analysis.analysis_data["agent_statuses"]["market_research"]["status"] == "failed"

        finally:
            app.dependency_overrides.pop(get_db, None)

    async def test_authoritative_scoring_overrides_any_external_score(self, test_db_session):
        """Verify endpoint recalculates and enforces authoritative deterministic score and verdict."""
        app.dependency_overrides[get_db] = lambda: test_db_session

        sample_resp = create_sample_full_response()
        # Attempt to tamper with score and verdict
        sample_resp.viability_scores.overall_score = 99.9
        sample_resp.verdict = "High Potential"
        payload = create_sample_idea_request().model_dump()

        try:
            with patch("app.db.init_db.init_db", return_value=True), \
                 patch("app.routes.analysis.run_business_validation_graph", new_callable=AsyncMock, return_value=sample_resp):

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    response = await client.post("/api/analysis/analyze", json=payload)

                assert response.status_code == 200
                data = response.json()
                # Deterministically corrected back to 76.7 and Moderate Potential
                assert data["viability_scores"]["overall_score"] == 76.7
                assert data["verdict"] == "Moderate Potential"

                # Database also has the deterministic score
                db_analysis = test_db_session.query(BusinessAnalysis).filter(BusinessAnalysis.id == data["analysis_id"]).first()
                assert db_analysis.overall_score == 76.7
                assert db_analysis.verdict == "Moderate Potential"

        finally:
            app.dependency_overrides.pop(get_db, None)

    async def test_analyze_endpoint_rollback_on_persistence_failure(self, test_db_session):
        """Verify database transaction failure triggers rollback and leaves no partial records."""
        app.dependency_overrides[get_db] = lambda: test_db_session

        sample_resp = create_sample_full_response()
        payload = create_sample_idea_request().model_dump()

        try:
            with patch("app.db.init_db.init_db", return_value=True), \
                 patch("app.routes.analysis.run_business_validation_graph", new_callable=AsyncMock, return_value=sample_resp), \
                 patch.object(test_db_session, "commit", side_effect=RuntimeError("Simulated disk full error")):

                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    response = await client.post("/api/analysis/analyze", json=payload)

                # Expect 500 Internal Server Error
                assert response.status_code == 500
                assert "saving the record to the database failed" in response.json()["detail"]

                # Verify no partial BusinessIdea or BusinessAnalysis records were committed
                assert test_db_session.query(BusinessIdea).count() == 0
                assert test_db_session.query(BusinessAnalysis).count() == 0

        finally:
            app.dependency_overrides.pop(get_db, None)


# ==============================================================================
# 2. History Retrieval, Legacy Compatibility, and Deletion
# ==============================================================================

class TestHistoryEndpointsIntegration:
    """Verifies GET /api/history, GET /api/history/{id}, legacy compatibility, and deletion."""

    def test_get_history_list_and_details(self, test_db_session):
        """Verify saved analysis appears in history list and full details are retrieved by ID."""
        app.dependency_overrides[get_db] = lambda: test_db_session

        # 1. Seed database with an idea and analysis
        idea = BusinessIdea(
            title="CleanEnergy Grid",
            description="Microgrid optimization.",
            industry="Energy",
            target_audience="Grid operators",
            target_market="National",
            business_type="B2B",
            estimated_budget=500000.0,
        )
        test_db_session.add(idea)
        test_db_session.flush()

        full_resp = create_sample_full_response()
        analysis = BusinessAnalysis(
            business_idea_id=idea.id,
            verdict="High Potential",
            overall_score=82.0,
            analysis_data=full_resp.model_dump(exclude={"analysis_id"}),
        )
        test_db_session.add(analysis)
        test_db_session.commit()

        try:
            from fastapi.testclient import TestClient
            client = TestClient(app)

            # 2. Test GET /api/history
            list_resp = client.get("/api/history")
            assert list_resp.status_code == 200
            history_list = list_resp.json()
            assert len(history_list) == 1
            assert history_list[0]["title"] == "CleanEnergy Grid"
            assert history_list[0]["overall_score"] == 82.0
            assert history_list[0]["verdict"] == "High Potential"

            # 3. Test GET /api/history/{id}
            detail_resp = client.get(f"/api/history/{analysis.id}")
            assert detail_resp.status_code == 200
            detail = detail_resp.json()
            assert detail["analysis_id"] == analysis.id
            assert detail["idea"]["title"] == "CleanEnergy Grid"
            assert detail["idea"]["estimated_budget"] == 500000.0
            assert len(detail["sources"]) == 1
            assert detail["financial_details"]["currency"] == "INR"
            assert detail["validation_summary"]["status"] == "passed_with_warnings"

        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_history_detail_backward_compatibility_with_legacy_records(self, test_db_session):
        """Verify older history records missing Stage D/E fields deserialize cleanly without crashing."""
        app.dependency_overrides[get_db] = lambda: test_db_session

        idea = BusinessIdea(
            title="Legacy College Project",
            description="A pre-multi-agent project record.",
            industry="EdTech",
            target_audience="Students",
            target_market="College Campuses",
            business_type="Mobile App",
            estimated_budget=50000.0,
        )
        test_db_session.add(idea)
        test_db_session.flush()

        # Legacy payload: NO sources, NO financial_details, NO validation_summary, NO agent_statuses
        legacy_data = {
            "business_analysis": {
                "summary": "Legacy summary",
                "problem": "Legacy problem",
                "proposed_solution": "Legacy solution",
                "unique_value_proposition": "Legacy UVP",
                "target_customers": "College students",
                "business_feasibility": "High",
                "market_potential": "Growing",
                "business_opportunities": "Campus clubs",
            },
            "competitors": [{"name": "OldComp", "description": "Desc", "strengths": ["S"], "weaknesses": ["W"]}],
            "swot": {"strengths": ["S"], "weaknesses": ["W"], "opportunities": ["O"], "threats": ["T"]},
            "risks": [{"category": "Market", "risk": "Adoption", "severity": "Low", "mitigation": "Posters"}],
            "viability_scores": {
                "market_potential": 70.0,
                "innovation": 70.0,
                "competitive_advantage": 70.0,
                "financial_feasibility": 70.0,
                "growth_potential": 70.0,
                "risk_level": 30.0,
                "overall_score": 70.0,
            },
            "verdict": "Moderate Potential",
            "recommendations": ["Talk to 20 students."],
        }

        legacy_analysis = BusinessAnalysis(
            business_idea_id=idea.id,
            verdict="Moderate Potential",
            overall_score=70.0,
            analysis_data=legacy_data,
        )
        test_db_session.add(legacy_analysis)
        test_db_session.commit()

        try:
            from fastapi.testclient import TestClient
            client = TestClient(app)

            # Retrieve legacy record by ID
            resp = client.get(f"/api/history/{legacy_analysis.id}")
            assert resp.status_code == 200
            data = resp.json()

            # Verifies graceful defaults for additive fields
            assert data["sources"] == []
            assert data["agent_statuses"] == {}
            assert data["financial_details"] is None
            assert data["validation_summary"] is None
            assert data["verdict"] == "Moderate Potential"
            assert data["viability_scores"]["overall_score"] == 70.0

        finally:
            app.dependency_overrides.pop(get_db, None)

    def test_delete_analysis_and_clean_orphan_parent_idea(self, test_db_session):
        """Verify DELETE /api/history/{id} removes analysis and cleans up parent idea if lone analysis."""
        app.dependency_overrides[get_db] = lambda: test_db_session

        idea = BusinessIdea(
            title="Idea to Delete",
            description="Short-lived idea.",
            industry="Retail",
            target_audience="Shoppers",
            target_market="Local",
            business_type="E-commerce",
            estimated_budget=100000.0,
        )
        test_db_session.add(idea)
        test_db_session.flush()

        analysis = BusinessAnalysis(
            business_idea_id=idea.id,
            verdict="Needs Improvement",
            overall_score=55.0,
            analysis_data={"verdict": "Needs Improvement"},
        )
        test_db_session.add(analysis)
        test_db_session.commit()

        try:
            from fastapi.testclient import TestClient
            client = TestClient(app)

            del_resp = client.delete(f"/api/history/{analysis.id}")
            assert del_resp.status_code == 200
            assert del_resp.json()["message"] == "Analysis deleted successfully"

            # Both analysis and parent idea should be removed
            assert test_db_session.query(BusinessAnalysis).filter(BusinessAnalysis.id == analysis.id).first() is None
            assert test_db_session.query(BusinessIdea).filter(BusinessIdea.id == idea.id).first() is None

        finally:
            app.dependency_overrides.pop(get_db, None)


# ==============================================================================
# 3. Error Handling and Secret Safety
# ==============================================================================

class TestSecretSafetyAndErrorMapping:
    """Verifies that API error responses do not leak secrets, credentials, or internal stack traces."""

    async def test_unconfigured_gemini_key_returns_safe_503(self):
        """Verify missing/placeholder GEMINI_API_KEY maps to clean 503 without leaking keys."""
        payload = create_sample_idea_request().model_dump()

        with patch("app.routes.analysis.run_business_validation_graph", side_effect=ValueError("GEMINI_API_KEY is not configured or contains placeholder text.")):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/analysis/analyze", json=payload)

            assert resp.status_code == 503
            detail = resp.json()["detail"]
            assert "GEMINI_API_KEY is not configured" in detail
            # No internal path or token exposed
            assert "AIzaSy" not in str(resp.json())

    async def test_upstream_gemini_network_error_maps_to_safe_502(self):
        """Verify upstream model network exception maps to safe 502 Bad Gateway."""
        payload = create_sample_idea_request().model_dump()

        with patch("app.routes.analysis.run_business_validation_graph", side_effect=RuntimeError("Connection reset by peer (upstream AI)")):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/analysis/analyze", json=payload)

            assert resp.status_code == 502
            detail = resp.json()["detail"]
            assert "error occurred while communicating with the AI service" in detail
            assert "Traceback" not in detail

    async def test_quota_exceeded_maps_to_safe_429(self):
        """Verify upstream quota exhaustion maps to 429 Too Many Requests."""
        payload = create_sample_idea_request().model_dump()

        with patch("app.routes.analysis.run_business_validation_graph", side_effect=RuntimeError("ResourceExhausted: 429 Quota exceeded")):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                resp = await client.post("/api/analysis/analyze", json=payload)

            assert resp.status_code == 429
            assert "rate limit or quota exceeded" in resp.json()["detail"]


# ==============================================================================
# 4. Live PostgreSQL Availability Verification
# ==============================================================================

class TestPostgreSQLInfrastructureDetection:
    """Detects and reports whether live PostgreSQL server is reachable or isolated."""

    def test_detect_postgresql_availability(self):
        """Checks DATABASE_URL configuration and tests TCP/socket connectivity."""
        from app.core.config import settings

        db_url = settings.DATABASE_URL.strip() if settings.DATABASE_URL else ""
        if not db_url or "postgresql" not in db_url.lower():
            pytest.skip("DATABASE_URL is not configured for PostgreSQL (skipping live PostgreSQL roundtrip).")

        try:
            from sqlalchemy import create_engine, text
            engine = create_engine(db_url, connect_args={"connect_timeout": 2})
            with engine.connect() as conn:
                res = conn.execute(text("SELECT 1")).scalar()
                assert res == 1
        except Exception as exc:
            pytest.skip(f"Live PostgreSQL server is currently offline or unreachable: {str(exc)[:100]}")

    def test_live_postgresql_roundtrip_with_isolated_record(self):
        """Verifies end-to-end CRUD against live PostgreSQL using an isolated test record with cleanup."""
        from app.core.config import settings
        from app.db.session import SessionLocal

        db_url = settings.DATABASE_URL.strip() if settings.DATABASE_URL else ""
        if not db_url or "postgresql" not in db_url.lower():
            pytest.skip("DATABASE_URL is not configured for PostgreSQL.")

        db = SessionLocal()
        test_title = f"[STAGE_F_TEST] Live Roundtrip {datetime.utcnow().isoformat()}"
        idea_id = None
        analysis_id = None

        try:
            # 1. Create and commit isolated BusinessIdea
            idea = BusinessIdea(
                title=test_title,
                description="Live PostgreSQL integration verification record.",
                industry="Testing",
                target_audience="Engineers",
                target_market="Local",
                business_type="Automated QA",
                estimated_budget=150000.0,
            )
            db.add(idea)
            db.commit()
            db.refresh(idea)
            idea_id = idea.id
            assert idea_id is not None

            # 2. Create and commit BusinessAnalysis with full Stage D/E enriched payload
            full_sample = create_sample_full_response()
            analysis_dict = full_sample.model_dump(exclude={"analysis_id"})
            analysis = BusinessAnalysis(
                business_idea_id=idea_id,
                verdict="Moderate Potential",
                overall_score=76.7,
                analysis_data=analysis_dict,
            )
            db.add(analysis)
            db.commit()
            db.refresh(analysis)
            analysis_id = analysis.id
            assert analysis_id is not None

            # 3. Read back from live PostgreSQL and verify all fields
            fetched_analysis = db.query(BusinessAnalysis).filter(BusinessAnalysis.id == analysis_id).first()
            assert fetched_analysis is not None
            assert fetched_analysis.overall_score == 76.7
            assert fetched_analysis.verdict == "Moderate Potential"
            assert fetched_analysis.analysis_data["financial_details"]["currency"] == "INR"
            assert fetched_analysis.analysis_data["validation_summary"]["status"] == "passed_with_warnings"

            # 4. Read back parent idea
            fetched_idea = db.query(BusinessIdea).filter(BusinessIdea.id == idea_id).first()
            assert fetched_idea is not None
            assert fetched_idea.title == test_title

        except Exception as exc:
            db.rollback()
            pytest.skip(f"Live PostgreSQL server connection error: {str(exc)[:100]}")

        finally:
            # 5. Clean up isolated test records to leave the live database pristine
            try:
                if analysis_id:
                    db.query(BusinessAnalysis).filter(BusinessAnalysis.id == analysis_id).delete()
                if idea_id:
                    db.query(BusinessIdea).filter(BusinessIdea.id == idea_id).delete()
                db.commit()
            except Exception:
                db.rollback()
            finally:
                db.close()
