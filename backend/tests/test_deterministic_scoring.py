import unittest
import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.services.scoring import calculate_overall_score, derive_verdict
from app.models.schemas import ViabilityScores
from pydantic import ValidationError


class TestDeterministicScoring(unittest.TestCase):
    """Unit tests for deterministic viability scoring, risk inversion, and verdict derivation."""

    def test_deterministic_overall_score_calculation(self):
        """Verify the equal-weight deterministic viability formula."""
        # Case 1: Identical metrics across all dimensions
        score = calculate_overall_score(
            market_potential=80.0,
            innovation=80.0,
            competitive_advantage=80.0,
            financial_feasibility=80.0,
            growth_potential=80.0,
            risk_level=20.0,  # Inverted contribution: 100 - 20 = 80.0
        )
        self.assertEqual(score, 80.0)

        # Case 2: Realistic varied metrics with 1-decimal rounding
        # (90 + 75 + 60 + 70 + 85 + (100 - 40)) / 6 = 440 / 6 = 73.3333... -> 73.3
        score2 = calculate_overall_score(
            market_potential=90.0,
            innovation=75.0,
            competitive_advantage=60.0,
            financial_feasibility=70.0,
            growth_potential=85.0,
            risk_level=40.0,
        )
        self.assertEqual(score2, 73.3)

    def test_risk_inversion(self):
        """Verify that higher risk strictly reduces the overall score and lower risk increases it."""
        # Baseline with moderate risk (risk_level = 50 -> risk_score = 50)
        base_score = calculate_overall_score(70.0, 70.0, 70.0, 70.0, 70.0, risk_level=50.0)

        # Safest risk (risk_level = 0 -> risk_score = 100)
        safe_score = calculate_overall_score(70.0, 70.0, 70.0, 70.0, 70.0, risk_level=0.0)

        # Extreme danger (risk_level = 100 -> risk_score = 0)
        dangerous_score = calculate_overall_score(70.0, 70.0, 70.0, 70.0, 70.0, risk_level=100.0)

        self.assertGreater(safe_score, base_score)
        self.assertGreater(base_score, dangerous_score)
        self.assertEqual(safe_score, round((70 * 5 + 100) / 6, 1))      # 450 / 6 = 75.0
        self.assertEqual(dangerous_score, round((70 * 5 + 0) / 6, 1))  # 350 / 6 = 58.3

    def test_verdict_thresholds(self):
        """Verify exact boundary threshold mapping for all four verdicts."""
        # 80.0 - 100.0 = High Potential
        self.assertEqual(derive_verdict(100.0), "High Potential")
        self.assertEqual(derive_verdict(80.0), "High Potential")

        # 65.0 - 79.9 = Moderate Potential
        self.assertEqual(derive_verdict(79.9), "Moderate Potential")
        self.assertEqual(derive_verdict(70.0), "Moderate Potential")
        self.assertEqual(derive_verdict(65.0), "Moderate Potential")

        # 50.0 - 64.9 = Needs Improvement
        self.assertEqual(derive_verdict(64.9), "Needs Improvement")
        self.assertEqual(derive_verdict(55.0), "Needs Improvement")
        self.assertEqual(derive_verdict(50.0), "Needs Improvement")

        # 0.0 - 49.9 = Low Potential
        self.assertEqual(derive_verdict(49.9), "Low Potential")
        self.assertEqual(derive_verdict(25.0), "Low Potential")
        self.assertEqual(derive_verdict(0.0), "Low Potential")

    def test_invalid_score_ranges(self):
        """Verify that out-of-bounds scores trigger validation errors."""
        # Out of bounds in calculate_overall_score
        with self.assertRaises(ValueError):
            calculate_overall_score(-5.0, 50.0, 50.0, 50.0, 50.0, 50.0)

        with self.assertRaises(ValueError):
            calculate_overall_score(50.0, 50.0, 105.0, 50.0, 50.0, 50.0)

        with self.assertRaises(ValueError):
            calculate_overall_score(50.0, 50.0, 50.0, 50.0, 50.0, -1.0)

        # Out of bounds in derive_verdict
        with self.assertRaises(ValueError):
            derive_verdict(-0.1)

        with self.assertRaises(ValueError):
            derive_verdict(100.1)

        # Out of bounds in Pydantic schema
        with self.assertRaises(ValidationError):
            ViabilityScores(
                market_potential=110.0,
                innovation=50.0,
                competitive_advantage=50.0,
                financial_feasibility=50.0,
                growth_potential=50.0,
                risk_level=50.0,
                overall_score=50.0,
            )

    def test_backward_compatibility_with_legacy_competition(self):
        """Verify that legacy JSON storing 'competition' automatically maps to 'competitive_advantage'."""
        legacy_data = {
            "market_potential": 85.0,
            "innovation": 75.0,
            "competition": 68.0,  # Legacy field
            "financial_feasibility": 80.0,
            "growth_potential": 82.0,
            "risk_level": 30.0,
            "overall_score": 76.7,
        }
        scores = ViabilityScores.model_validate(legacy_data)
        self.assertEqual(scores.competitive_advantage, 68.0)
        self.assertEqual(scores.competition, 68.0)

        # New format with 'competitive_advantage'
        new_data = {
            "market_potential": 85.0,
            "innovation": 75.0,
            "competitive_advantage": 72.0,
            "financial_feasibility": 80.0,
            "growth_potential": 82.0,
            "risk_level": 30.0,
            "overall_score": 77.3,
        }
        scores2 = ViabilityScores.model_validate(new_data)
        self.assertEqual(scores2.competitive_advantage, 72.0)
        self.assertEqual(scores2.competition, 72.0)


class TestDatabasePersistenceAndHistory(unittest.TestCase):
    """Integration test verifying persistence and history retrieval of deterministic score."""

    def test_calculated_score_persistence_and_history(self):
        """Verify that deterministic overall_score and verdict are persisted in PostgreSQL and returned via history."""
        from app.db.session import SessionLocal
        from app.models.db_models import BusinessIdea, BusinessAnalysis
        from app.routes.history import get_analysis_by_id

        db = SessionLocal()
        try:
            # 1. Create temporary test idea
            test_idea = BusinessIdea(
                title="Deterministic Scoring Verification Startup",
                description="Testing deterministic viability score calculation and history retrieval.",
                industry="FinTech",
                target_audience="Founders",
                target_market="National",
                business_type="SaaS",
                estimated_budget=200000.0,
            )
            db.add(test_idea)
            db.flush()

            # 2. Dimensions
            dim_market = 88.0
            dim_innov = 72.0
            dim_comp = 66.0
            dim_fin = 84.0
            dim_growth = 80.0
            dim_risk = 36.0  # risk_score = 100 - 36 = 64.0
            # Expected sum = 88 + 72 + 66 + 84 + 80 + 64 = 454.0
            # 454 / 6 = 75.6666... -> 75.7
            expected_score = calculate_overall_score(
                dim_market, dim_innov, dim_comp, dim_fin, dim_growth, dim_risk
            )
            expected_verdict = derive_verdict(expected_score)
            self.assertEqual(expected_score, 75.7)
            self.assertEqual(expected_verdict, "Moderate Potential")

            # 3. Create analysis record using calculated values
            analysis_dict = {
                "business_analysis": {
                    "summary": "Verification summary",
                    "problem": "Verification problem",
                    "proposed_solution": "Verification solution",
                    "unique_value_proposition": "Verification UVP",
                    "target_customers": "Founders",
                    "business_feasibility": "High",
                    "market_potential": "Large",
                    "business_opportunities": "Expansion"
                },
                "competitors": [],
                "swot": {
                    "strengths": ["Strong team"],
                    "weaknesses": ["Early stage"],
                    "opportunities": ["Big market"],
                    "threats": ["Competition"]
                },
                "risks": [],
                "recommendations": ["Build MVP"],
                "viability_scores": {
                    "market_potential": dim_market,
                    "innovation": dim_innov,
                    "competitive_advantage": dim_comp,
                    "competition": dim_comp,
                    "financial_feasibility": dim_fin,
                    "growth_potential": dim_growth,
                    "risk_level": dim_risk,
                    "overall_score": expected_score,
                },
                "verdict": expected_verdict,
            }

            test_analysis = BusinessAnalysis(
                business_idea_id=test_idea.id,
                verdict=expected_verdict,
                overall_score=expected_score,
                analysis_data=analysis_dict,
            )
            db.add(test_analysis)
            db.commit()
            db.refresh(test_analysis)

            analysis_id = test_analysis.id

            # 4. Verify DB row
            self.assertEqual(test_analysis.overall_score, 75.7)
            self.assertEqual(test_analysis.verdict, "Moderate Potential")

            # 5. Verify history route returns the calculated score
            history_detail = get_analysis_by_id(analysis_id, db=db)
            self.assertEqual(history_detail.viability_scores.overall_score, 75.7)
            self.assertEqual(history_detail.verdict, "Moderate Potential")
            self.assertEqual(history_detail.viability_scores.competitive_advantage, 66.0)

            # 6. Clean up
            db.delete(test_analysis)
            db.delete(test_idea)
            db.commit()

        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
