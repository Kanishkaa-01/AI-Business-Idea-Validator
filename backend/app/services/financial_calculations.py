"""
Deterministic financial and unit-economics calculations for business validation.
Performs pure-Python arithmetic for margins, break-even thresholds, runway, and scenarios.
Enforces zero-denominator protection, boundary validation, and currency preservation.
"""
import math
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("uvicorn.error")

SUPPORTED_CURRENCY_SYMBOLS: Dict[str, str] = {
    "INR": "₹",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
    "CAD": "CA$",
    "AUD": "A$",
    "SGD": "S$",
    "AED": "AED",
    "CHF": "CHF",
    "CNY": "¥",
    "HKD": "HK$",
    "NZD": "NZ$",
    "SEK": "kr",
    "KRW": "₩",
    "BRL": "R$",
    "MXN": "MX$",
    "ZAR": "R",
    "SAR": "SAR",
    "MYR": "RM",
    "IDR": "Rp",
    "THB": "฿",
    "TRY": "₺",
    "PLN": "zł",
    "PHP": "₱",
    "NOK": "kr",
    "DKK": "kr",
    "VND": "₫",
    "EGP": "EGP",
    "NGN": "₦",
}


def get_currency_symbol(currency: str = "INR") -> str:
    """Returns the conventional currency symbol for an ISO 4217 code."""
    code = (currency or "INR").strip().upper()
    return SUPPORTED_CURRENCY_SYMBOLS.get(code, f"{code} ")


def verify_currency_match(currency_a: Optional[str], currency_b: Optional[str]) -> None:
    """
    Validates that two currency codes match.
    Raises ValueError if different currencies are combined without exchange rate conversion.
    """
    if currency_a and currency_b:
        code_a = currency_a.strip().upper()
        code_b = currency_b.strip().upper()
        if code_a != code_b:
            raise ValueError(
                f"Cannot combine amounts with different currencies ('{code_a}' vs '{code_b}') "
                f"without an explicit exchange rate conversion."
            )



def calculate_gross_margin(
    revenue: Optional[float],
    cogs: Optional[float],
    currency_revenue: Optional[str] = None,
    currency_cogs: Optional[str] = None,
) -> Optional[float]:
    if currency_revenue and currency_cogs:
        verify_currency_match(currency_revenue, currency_cogs)
    """
    Calculates gross margin percentage deterministically:
      gross_margin = ((revenue - cogs) / revenue) * 100.0

    Returns None if:
      - Either value is None
      - revenue <= 0 (avoids division by zero and undefined negative bases)
      - cogs < 0 (invalid cost figure)
    """
    if revenue is None or cogs is None:
        return None

    try:
        rev = float(revenue)
        cost = float(cogs)
    except (ValueError, TypeError):
        return None

    if rev <= 0 or cost < 0:
        return None

    margin = ((rev - cost) / rev) * 100.0
    # Round to 2 decimal places and cap realistic bounds
    return round(margin, 2)


def calculate_break_even_units(
    fixed_costs: Optional[float],
    unit_price: Optional[float],
    unit_variable_cost: Optional[float],
    currency_fixed: Optional[str] = None,
    currency_price: Optional[str] = None,
    currency_variable: Optional[str] = None,
) -> Optional[int]:
    if currency_fixed and currency_price:
        verify_currency_match(currency_fixed, currency_price)
    if currency_price and currency_variable:
        verify_currency_match(currency_price, currency_variable)
    """
    Calculates sales units required to break even:
      contribution_margin = unit_price - unit_variable_cost
      break_even_units = ceil(fixed_costs / contribution_margin)

    Returns None if:
      - Any input is None
      - unit_price <= 0 or fixed_costs < 0 or unit_variable_cost < 0
      - contribution_margin <= 0 (unit economics cannot recover fixed costs)
    """
    if fixed_costs is None or unit_price is None or unit_variable_cost is None:
        return None

    try:
        fc = float(fixed_costs)
        p = float(unit_price)
        vc = float(unit_variable_cost)
    except (ValueError, TypeError):
        return None

    if fc < 0 or p <= 0 or vc < 0:
        return None

    cm = p - vc
    if cm <= 0:
        # Per-unit price does not cover unit variable costs; break-even is mathematically impossible
        return None

    units = math.ceil(fc / cm)
    return int(units)


def estimate_runway_months(
    initial_budget: Optional[float],
    monthly_burn: Optional[float],
    currency_budget: Optional[str] = None,
    currency_burn: Optional[str] = None,
) -> Optional[int]:
    if currency_budget and currency_burn:
        verify_currency_match(currency_budget, currency_burn)
    """
    Estimates operational runway in whole months given initial capital and monthly net burn rate:
      runway_months = floor(initial_budget / monthly_burn)

    Returns None if:
      - Either input is None
      - monthly_burn <= 0 (no burn or cash-flow positive)
    Returns 0 if initial_budget <= 0.
    """
    if initial_budget is None or monthly_burn is None:
        return None

    try:
        budget = float(initial_budget)
        burn = float(monthly_burn)
    except (ValueError, TypeError):
        return None

    if burn <= 0:
        return None

    if budget <= 0:
        return 0

    runway = int(budget // burn)
    return max(0, runway)


def calculate_break_even_timeframe_months(
    startup_costs: Optional[float],
    monthly_net_profit: Optional[float],
    currency_costs: Optional[str] = None,
    currency_profit: Optional[str] = None,
) -> Optional[int]:
    if currency_costs and currency_profit:
        verify_currency_match(currency_costs, currency_profit)
    """
    Estimates months required to recoup one-time startup capital from recurring monthly net profits:
      break_even_months = ceil(startup_costs / monthly_net_profit)

    Returns None if:
      - Either input is None
      - monthly_net_profit <= 0 (unprofitable operation)
      - startup_costs < 0
    Returns 0 if startup_costs == 0.
    """
    if startup_costs is None or monthly_net_profit is None:
        return None

    try:
        sc = float(startup_costs)
        np = float(monthly_net_profit)
    except (ValueError, TypeError):
        return None

    if sc < 0 or np <= 0:
        return None

    if sc == 0:
        return 0

    months = math.ceil(sc / np)
    return int(months)


def calculate_scenario_projections(
    base_monthly_revenue: Optional[float],
    base_monthly_costs: Optional[float],
    currency: str = "INR",
) -> Dict[str, Any]:
    """
    Calculates deterministic 3-scenario monthly profit projections:
      - Conservative: Revenue -20%, Costs +15%
      - Base Case:    Revenue 100%, Costs 100%
      - Optimistic:   Revenue +25%, Costs -10%

    Explicitly flags outputs as estimates based on supplied assumptions.
    Returns clear status if inputs are missing.
    """
    currency_label = get_currency_symbol(currency)

    if base_monthly_revenue is None or base_monthly_costs is None:
        return {
            "status": "unavailable",
            "reason": "Missing baseline monthly revenue or cost figures for scenario modeling.",
            "currency": currency,
            "scenarios": {},
        }

    try:
        rev = float(base_monthly_revenue)
        costs = float(base_monthly_costs)
    except (ValueError, TypeError):
        return {
            "status": "invalid_inputs",
            "reason": "Non-numeric values provided for monthly revenue or costs.",
            "currency": currency,
            "scenarios": {},
        }

    if rev < 0 or costs < 0:
        return {
            "status": "invalid_inputs",
            "reason": "Negative values cannot be used for scenario projections.",
            "currency": currency,
            "scenarios": {},
        }

    scenarios = {
        "conservative": {
            "assumption": "Revenue -20%, Costs +15%",
            "monthly_revenue": round(rev * 0.80, 2),
            "monthly_costs": round(costs * 1.15, 2),
            "monthly_net_profit": round((rev * 0.80) - (costs * 1.15), 2),
            "currency": currency,
            "formatted_profit": f"{currency_label}{round((rev * 0.80) - (costs * 1.15), 2):,}",
        },
        "base_case": {
            "assumption": "Baseline estimated revenue and operational costs",
            "monthly_revenue": round(rev, 2),
            "monthly_costs": round(costs, 2),
            "monthly_net_profit": round(rev - costs, 2),
            "currency": currency,
            "formatted_profit": f"{currency_label}{round(rev - costs, 2):,}",
        },
        "optimistic": {
            "assumption": "Revenue +25%, Costs -10%",
            "monthly_revenue": round(rev * 1.25, 2),
            "monthly_costs": round(costs * 0.90, 2),
            "monthly_net_profit": round((rev * 1.25) - (costs * 0.90), 2),
            "currency": currency,
            "formatted_profit": f"{currency_label}{round((rev * 1.25) - (costs * 0.90), 2):,}",
        },
    }

    return {
        "status": "calculated",
        "currency": currency,
        "scenarios": scenarios,
        "note": "Projections are deterministic arithmetic estimates based on explicit user assumptions.",
    }


def assess_budget_adequacy(
    initial_budget: float,
    estimated_startup_costs: Optional[float],
    currency: str = "INR",
) -> str:
    """
    Produces a qualitative budget adequacy evaluation while strictly preserving currency labels.
    """
    currency_label = get_currency_symbol(currency)

    if initial_budget < 0:
        return f"Invalid negative budget provided: {currency_label}{initial_budget:,.0f}."

    if estimated_startup_costs is None:
        return (
            f"Initial budget of {currency_label}{initial_budget:,.0f} ({currency}) provided. "
            "Specific startup cost breakdown required to assess adequacy."
        )

    if estimated_startup_costs <= 0:
        return (
            f"Initial budget of {currency_label}{initial_budget:,.0f} ({currency}) appears adequate "
            "for an asset-light concept with negligible upfront capital requirements."
        )

    ratio = initial_budget / estimated_startup_costs

    if ratio >= 1.5:
        return (
            f"Strong: Initial budget ({currency_label}{initial_budget:,.0f}) covers estimated upfront costs "
            f"({currency_label}{estimated_startup_costs:,.0f}) with a comfortable ~{round((ratio - 1) * 100)}% working capital cushion."
        )
    elif ratio >= 1.0:
        return (
            f"Adequate: Initial budget ({currency_label}{initial_budget:,.0f}) covers estimated setup costs "
            f"({currency_label}{estimated_startup_costs:,.0f}) but leaves limited buffer for initial operating deficits."
        )
    else:
        deficit = estimated_startup_costs - initial_budget
        return (
            f"Constrained: Initial budget ({currency_label}{initial_budget:,.0f}) falls short of estimated setup costs "
            f"({currency_label}{estimated_startup_costs:,.0f}) by approximately {currency_label}{deficit:,.0f} ({currency}). "
            "Leaner MVP scoping or phased deployment recommended."
        )
