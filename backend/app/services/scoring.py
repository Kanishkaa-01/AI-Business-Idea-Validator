"""
Deterministic viability scoring service for the AI-Powered Business Idea Validator.

Formulas:
  1. Risk Inversion:
     risk_score = 100.0 - risk_level

  2. Deterministic Overall Score:
     overall_score = (
         market_potential
         + innovation
         + competitive_advantage
         + financial_feasibility
         + growth_potential
         + (100.0 - risk_level)
     ) / 6.0

     Rounded to one decimal place.

  3. Deterministic Verdict Derivation:
     - 80.0 to 100.0 = "High Potential"
     - 65.0 to 79.9  = "Moderate Potential"
     - 50.0 to 64.9  = "Needs Improvement"
     -  0.0 to 49.9  = "Low Potential"
"""

from typing import Literal

VerdictType = Literal["High Potential", "Moderate Potential", "Needs Improvement", "Low Potential"]


def calculate_overall_score(
    market_potential: float,
    innovation: float,
    competitive_advantage: float,
    financial_feasibility: float,
    growth_potential: float,
    risk_level: float,
) -> float:
    """
    Deterministically computes the composite viability score from the six dimensions.

    All inputs must be within [0.0, 100.0].
    Risk level is inverted so that lower risk contributes higher to the overall score.
    The final score is rounded to one decimal place.
    """
    for name, val in [
        ("market_potential", market_potential),
        ("innovation", innovation),
        ("competitive_advantage", competitive_advantage),
        ("financial_feasibility", financial_feasibility),
        ("growth_potential", growth_potential),
        ("risk_level", risk_level),
    ]:
        if val < 0.0 or val > 100.0:
            raise ValueError(f"{name} must be between 0.0 and 100.0, got {val}")

    # Risk inversion: lower risk level = higher positive contribution
    risk_score = 100.0 - risk_level

    total = (
        market_potential
        + innovation
        + competitive_advantage
        + financial_feasibility
        + growth_potential
        + risk_score
    )
    score = total / 6.0
    return round(score, 1)


def derive_verdict(overall_score: float) -> VerdictType:
    """
    Deterministically derives the qualitative validation verdict from the calculated overall score.

    Thresholds:
      - 80.0 to 100.0: High Potential
      - 65.0 to 79.9:  Moderate Potential
      - 50.0 to 64.9:  Needs Improvement
      -  0.0 to 49.9:  Low Potential
    """
    if overall_score < 0.0 or overall_score > 100.0:
        raise ValueError(f"overall_score must be between 0.0 and 100.0, got {overall_score}")

    if overall_score >= 80.0:
        return "High Potential"
    elif overall_score >= 65.0:
        return "Moderate Potential"
    elif overall_score >= 50.0:
        return "Needs Improvement"
    else:
        return "Low Potential"
