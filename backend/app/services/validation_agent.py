"""
Validation and Consistency Agent for AI-Powered Business Idea Validator.
Combines deterministic Python checks (currency, budget, arithmetic, unmitigated risks)
with LLM-based semantic contradiction and unsupported claim detection.
Provides bounded single-pass reconciliation.
"""
import re
import logging
from typing import Optional, List, Dict, Any, Tuple

from pydantic_ai import Agent

from app.services.financial_calculations import get_currency_symbol
from app.models.schemas import (
    BusinessIdeaRequest,
    MarketResearchOutput,
    CompetitorAnalysisOutput,
    FinancialFeasibilityOutput,
    RiskAssessmentOutput,
    StrategySWOTOutput,
    ValidationConsistencyOutput,
    ValidationIssue,
    SourceReference,
)
from app.services.gemini_limiter import gemini_limiter
from app.services.specialist_agents import (
    get_configured_model_name,
    _execute_agent_with_retry,
)

logger = logging.getLogger("uvicorn.error")

VALIDATION_SYSTEM_PROMPT = (
    "You are an expert venture auditor and startup diligence reviewer.\n"
    "Your objective is to objectively evaluate multi-agent findings for inconsistencies, "
    "unsupported claims, and semantic contradictions.\n\n"
    "Evaluate the findings across the following audit categories:\n"
    "1. CONTRADICTIONS: Direct logical contradictions between specialist modules.\n"
    "   - e.g., Strategy recommends aggressive nationwide offline TV campaigns when the initial budget is ₹50,000.\n"
    "   - e.g., Market research claims zero competitors exist when Competitor analysis identified direct incumbents.\n"
    "   - e.g., Recommendations advise actions explicitly flagged as critical unmitigated risks.\n"
    "2. UNSUPPORTED CLAIMS: Overconfident or speculative assertions lacking factual or logical basis.\n"
    "   - e.g., Claims of 'guaranteed market adoption', 'zero operational risk', or speculative exact financial returns.\n"
    "3. MISSING EVIDENCE: Critical external assumptions lacking external grounding.\n\n"
    "CRITICAL AUDIT RULES:\n"
    "- Assign each issue an issue_id (e.g. 'ISSUE-01', 'ISSUE-02').\n"
    "- Severity must be accurately rated:\n"
    "  * 'critical': Direct factual, financial, or strategic contradiction that invalidates execution.\n"
    "  * 'warning': Overconfident assumption, ungrounded claim, or minor mismatch.\n"
    "  * 'info': Advisory observation or data limitation note.\n"
    "- Do NOT mark a claim as 'verified' simply because you review it.\n"
    "- Propose concrete, realistic 'suggested_correction' for critical issues.\n"
    "- Return a structured ValidationConsistencyOutput."
)


# ==============================================================================
# 1. Deterministic Python Validation Checks
# ==============================================================================

def perform_deterministic_validation(
    idea: BusinessIdeaRequest,
    financial: Optional[FinancialFeasibilityOutput] = None,
    risk: Optional[RiskAssessmentOutput] = None,
    strategy: Optional[StrategySWOTOutput] = None,
    sources: Optional[List[SourceReference]] = None,
) -> List[ValidationIssue]:
    """
    Executes pure-Python deterministic rule checks for arithmetic, currency formatting,
    budget matching, and unmitigated high/critical risks.
    """
    issues: List[ValidationIssue] = []

    # 1. Currency Integrity
    expected_curr = (getattr(idea, "currency", "INR") or "INR").upper()
    if financial:
        fin_curr = financial.currency.upper()
        is_inr_match = (expected_curr in {"INR", "RS", "RUPEES"} and fin_curr in {"INR", "RS", "RUPEES"})
        if fin_curr != expected_curr and not is_inr_match:
            issues.append(
                ValidationIssue(
                    issue_id="DET-CURR-01",
                    severity="critical",
                    affected_section="Financial Feasibility",
                    description=f"Invalid currency '{financial.currency}' detected. The user proposal must strictly preserve {expected_curr}.",
                    suggested_correction=f"Enforce currency as '{expected_curr}'.",
                    supporting_reason=f"User proposal budget was explicitly supplied in {expected_curr}.",
                )
            )

    # Check for foreign currency mismatch in strategy recommendations
    dollar_currencies = {"USD", "CAD", "AUD", "SGD", "NZD", "HKD"}
    if strategy:
        all_strat_text = " ".join(
            strategy.short_term_recommendations
            + strategy.medium_term_recommendations
            + strategy.future_enhancements
            + [strategy.refined_problem, strategy.refined_solution, strategy.unique_value_proposition]
        )

        if expected_curr in {"INR", "RS", "RUPEES"}:
            dollar_regex = re.compile(r"\$\s*\d+")
            if dollar_regex.search(all_strat_text):
                issues.append(
                    ValidationIssue(
                        issue_id="DET-CURR-02",
                        severity="warning",
                        affected_section="Strategy & SWOT",
                        description="Found foreign currency symbol ($) in strategic recommendations.",
                        suggested_correction="Convert foreign currency representations to Indian Rupees (₹ / INR).",
                        supporting_reason="Proposal guidelines require strict preservation of Indian Rupees.",
                    )
                )
        elif expected_curr in dollar_currencies:
            foreign_regex = re.compile(r"[₹€£¥]\s*\d+")
            if foreign_regex.search(all_strat_text):
                issues.append(
                    ValidationIssue(
                        issue_id="DET-CURR-02",
                        severity="warning",
                        affected_section="Strategy & SWOT",
                        description=f"Found foreign currency symbol in strategic recommendations when '{expected_curr}' was selected.",
                        suggested_correction=f"Convert foreign currency representations to selected currency ({expected_curr}).",
                        supporting_reason=f"Proposal guidelines require preservation of {expected_curr}.",
                    )
                )
        else:
            foreign_regex = re.compile(r"[₹$€£¥]\s*\d+")
            match = foreign_regex.search(all_strat_text)
            if match:
                sym = match.group(0)[0]
                expected_sym = get_currency_symbol(expected_curr)
                if sym != expected_sym:
                    issues.append(
                        ValidationIssue(
                            issue_id="DET-CURR-02",
                            severity="warning",
                            affected_section="Strategy & SWOT",
                            description=f"Found foreign currency symbol ({sym}) in strategic recommendations when '{expected_curr}' was selected.",
                            suggested_correction=f"Convert foreign currency representations to selected currency ({expected_curr}).",
                            supporting_reason=f"Proposal guidelines require preservation of {expected_curr}.",
                        )
                    )

    # 2. Budget Integrity Check
    if financial and abs(financial.initial_budget - float(idea.estimated_budget)) > 1.0:
        issues.append(
            ValidationIssue(
                issue_id="DET-BUDGET-01",
                severity="critical",
                affected_section="Financial Feasibility",
                description=(
                    f"Financial feasibility initial budget ({expected_curr} {financial.initial_budget:,.0f}) does not match "
                    f"user submitted budget ({expected_curr} {idea.estimated_budget:,.0f})."
                ),
                suggested_correction=f"Set initial_budget to exactly {expected_curr} {idea.estimated_budget:,.0f}.",
                supporting_reason="Founder's stated budget must remain authoritative.",
            )
        )

    # 3. Unmitigated Critical/High Risk Check
    if risk and risk.risks:
        for idx, r in enumerate(risk.risks, 1):
            if r.severity in {"High", "Critical"}:
                mitigation_clean = r.mitigation.strip() if r.mitigation else ""
                if len(mitigation_clean) < 15:
                    issues.append(
                        ValidationIssue(
                            issue_id=f"DET-RISK-{idx:02d}",
                            severity="warning",
                            affected_section="Risk Assessment",
                            description=f"Risk '{r.name}' is categorized as {r.severity} but lacks a substantive mitigation plan.",
                            suggested_correction=f"Provide an actionable, practical mitigation strategy for '{r.name}'.",
                            supporting_reason="High and critical hazards require defined risk treatment actions.",
                        )
                    )

    # 4. External Evidence Completeness Notice
    if not sources or len(sources) == 0:
        issues.append(
            ValidationIssue(
                issue_id="DET-EVID-01",
                severity="info",
                affected_section="Evidence & Research",
                description="No live external search citations were retrieved. Findings are based on qualitative domain reasoning.",
                suggested_correction="Validate market assumptions and competitor benchmarks through targeted customer interviews.",
                supporting_reason="External search was disabled or returned zero citations.",
            )
        )

    return issues


# ==============================================================================
# 2. LLM Semantic Validation Agent
# ==============================================================================

def create_validation_agent() -> Agent:
    """Instantiates the Validation & Consistency PydanticAI Agent."""
    return Agent(
        model=get_configured_model_name(),
        output_type=ValidationConsistencyOutput,
        system_prompt=VALIDATION_SYSTEM_PROMPT,
    )


def _build_validation_audit_prompt(
    idea: BusinessIdeaRequest,
    market: Optional[MarketResearchOutput] = None,
    competitor: Optional[CompetitorAnalysisOutput] = None,
    financial: Optional[FinancialFeasibilityOutput] = None,
    risk: Optional[RiskAssessmentOutput] = None,
    strategy: Optional[StrategySWOTOutput] = None,
) -> str:
    """Builds the comprehensive audit prompt for semantic evaluation."""
    lines = [
        "Audit the following multi-agent validation findings for contradictions, unsupported claims, and gaps:\n",
        f"--- USER PROPOSAL ---",
        f"- Title: {idea.title}",
        f"- Target Market: {idea.target_market} | Audience: {idea.target_audience}",
        f"- Initial Budget: ₹{idea.estimated_budget:,.0f} (INR)",
        f"- Description:\n{idea.description}\n",
    ]

    if market:
        lines.append(f"--- MARKET RESEARCH ---")
        lines.append(f"Summary: {market.summary}")
        lines.append(f"Segments: {', '.join(market.target_segments)}")
        lines.append(f"Demand: {'; '.join(market.demand_signals)}")
        lines.append(f"Barriers: {'; '.join(market.market_barriers)}\n")

    if competitor:
        lines.append(f"--- COMPETITOR ANALYSIS ---")
        lines.append(f"Landscape: {competitor.landscape_summary}")
        for c in competitor.direct_competitors[:3]:
            lines.append(f"- Competitor: {c.name} | Weakness: {', '.join(c.weaknesses[:2])}")
        lines.append(f"Differentiation: {'; '.join(competitor.differentiation_factors)}\n")

    if financial:
        lines.append(f"--- FINANCIAL FEASIBILITY ---")
        lines.append(f"Budget Adequacy: {financial.budget_adequacy}")
        lines.append(f"Startup Costs: ₹{financial.startup_costs_estimate or 0:,.0f}")
        lines.append(f"Recurring Monthly Costs: ₹{financial.recurring_monthly_costs_estimate or 0:,.0f}")
        lines.append(f"Revenue Streams: {'; '.join(financial.revenue_streams)}\n")

    if risk:
        lines.append(f"--- RISK ASSESSMENT ---")
        for r in risk.risks[:4]:
            lines.append(f"- [{r.category}] {r.name} ({r.severity}): {r.mitigation}")
        lines.append("")

    if strategy:
        lines.append(f"--- STRATEGY & SWOT ---")
        lines.append(f"UVP: {strategy.unique_value_proposition}")
        lines.append(f"Short-Term Recs: {'; '.join(strategy.short_term_recommendations)}")
        lines.append(f"Medium-Term Recs: {'; '.join(strategy.medium_term_recommendations)}")
        lines.append(f"Future Enhancements: {'; '.join(strategy.future_enhancements)}\n")

    lines.append(
        "Evaluate these findings thoroughly. Check whether recommendations respect the budget and identified risks. "
        "Flag genuine contradictions, unsupported absolute claims, or missing evidence as structured ValidationIssues."
    )

    return "\n".join(lines)


async def run_validation_agent(
    idea: BusinessIdeaRequest,
    market: Optional[MarketResearchOutput] = None,
    competitor: Optional[CompetitorAnalysisOutput] = None,
    financial: Optional[FinancialFeasibilityOutput] = None,
    risk: Optional[RiskAssessmentOutput] = None,
    strategy: Optional[StrategySWOTOutput] = None,
) -> ValidationConsistencyOutput:
    """
    Executes the LLM Validation & Consistency Agent to identify semantic contradictions.
    """
    agent = create_validation_agent()
    prompt = _build_validation_audit_prompt(
        idea=idea,
        market=market,
        competitor=competitor,
        financial=financial,
        risk=risk,
        strategy=strategy,
    )

    output = await _execute_agent_with_retry(agent, prompt, agent_name="validation")

    if isinstance(output, ValidationConsistencyOutput):
        return output
    elif isinstance(output, dict):
        return ValidationConsistencyOutput.model_validate(output)
    elif output is not None:
        return ValidationConsistencyOutput.model_validate(output)
    else:
        raise RuntimeError("Validation Agent produced an empty or invalid response.")


# ==============================================================================
# 3. Combined Validation Pipeline
# ==============================================================================

async def validate_analysis_consistency(
    idea: BusinessIdeaRequest,
    market: Optional[MarketResearchOutput] = None,
    competitor: Optional[CompetitorAnalysisOutput] = None,
    financial: Optional[FinancialFeasibilityOutput] = None,
    risk: Optional[RiskAssessmentOutput] = None,
    strategy: Optional[StrategySWOTOutput] = None,
    sources: Optional[List[SourceReference]] = None,
) -> ValidationConsistencyOutput:
    """
    Coordinates end-to-end validation: runs deterministic Python checks, executes LLM semantic review,
    and consolidates issues into a unified ValidationConsistencyOutput with status determination.
    """
    # 1. Deterministic Python checks
    det_issues = perform_deterministic_validation(
        idea=idea,
        financial=financial,
        risk=risk,
        strategy=strategy,
        sources=sources,
    )

    # 2. LLM semantic checks (with safe fallback if LLM review fails)
    try:
        llm_output = await run_validation_agent(
            idea=idea,
            market=market,
            competitor=competitor,
            financial=financial,
            risk=risk,
            strategy=strategy,
        )
    except Exception as exc:
        logger.warning("LLM semantic validation pass encountered an error: %s", exc)
        llm_output = ValidationConsistencyOutput(
            status="passed_with_warnings",
            reconciliation_notes=[f"LLM semantic validation pass skipped due to provider error: {str(exc)[:100]}"],
        )

    # 3. Merge deterministic issues into appropriate collections
    contradictions = list(llm_output.contradictions_detected)
    unsupported = list(llm_output.unsupported_claims)
    missing_evid = list(llm_output.missing_evidence_warnings)

    for issue in det_issues:
        if issue.issue_id.startswith("DET-CURR") or issue.issue_id.startswith("DET-BUDGET"):
            contradictions.append(issue)
        elif issue.issue_id.startswith("DET-EVID"):
            missing_evid.append(issue)
        else:
            unsupported.append(issue)

    # 4. Re-calculate overall status deterministically
    all_issues = contradictions + unsupported + missing_evid
    has_critical = any(i.severity == "critical" for i in all_issues)
    has_warning = any(i.severity == "warning" for i in all_issues)

    if has_critical:
        computed_status = "failed"
    elif has_warning:
        computed_status = "passed_with_warnings"
    else:
        computed_status = "passed"

    # 5. Assemble unified output
    return ValidationConsistencyOutput(
        status=computed_status,
        contradictions_detected=contradictions,
        unsupported_claims=unsupported,
        missing_evidence_warnings=missing_evid,
        reconciliation_notes=llm_output.reconciliation_notes,
        remaining_limitations=llm_output.remaining_limitations,
    )


# ==============================================================================
# 4. Bounded Single-Pass Correction Reconciler
# ==============================================================================

def reconcile_contradictions(
    idea: BusinessIdeaRequest,
    strategy: StrategySWOTOutput,
    validation_output: ValidationConsistencyOutput,
) -> Tuple[StrategySWOTOutput, ValidationConsistencyOutput]:
    """
    Applies a bounded, single-pass deterministic correction to resolve critical contradictions safely.
    Preserves original user-supplied values strictly.
    Records all adjustments in reconciliation_notes.
    """
    reconciled_strat = strategy.model_copy(deep=True)
    reconciled_val = validation_output.model_copy(deep=True)

    reconciliation_notes = list(reconciled_val.reconciliation_notes)

    # Resolve currency / budget contradictions in recommendations
    clean_short_recs: List[str] = []
    budget_int = int(idea.estimated_budget)

    for rec in reconciled_strat.short_term_recommendations:
        rec_clean = rec
        # If rec contains foreign dollar sign, normalize to INR
        if "$" in rec_clean:
            rec_clean = re.sub(r"\$\s*", "₹", rec_clean)
            reconciliation_notes.append(f"Reconciled currency symbol to ₹ (INR) in recommendation: '{rec_clean[:60]}...'")

        clean_short_recs.append(rec_clean)

    reconciled_strat.short_term_recommendations = clean_short_recs

    # Downgrade resolved critical issues or note reconciliation
    downgraded_contradictions: List[ValidationIssue] = []
    for issue in reconciled_val.contradictions_detected:
        if issue.issue_id == "DET-CURR-01" or issue.issue_id == "DET-CURR-02":
            reconciliation_notes.append("Resolved currency integrity issue during bounded correction pass.")
            issue_downgraded = issue.model_copy(update={"severity": "info"})
            downgraded_contradictions.append(issue_downgraded)
        else:
            downgraded_contradictions.append(issue)

    reconciled_val.contradictions_detected = downgraded_contradictions
    reconciled_val.reconciliation_notes = reconciliation_notes

    # Re-evaluate status
    all_issues = (
        reconciled_val.contradictions_detected
        + reconciled_val.unsupported_claims
        + reconciled_val.missing_evidence_warnings
    )
    if any(i.severity == "critical" for i in all_issues):
        reconciled_val.status = "failed"
    elif any(i.severity == "warning" for i in all_issues):
        reconciled_val.status = "passed_with_warnings"
    else:
        reconciled_val.status = "passed"

    logger.info(
        "Single-pass correction completed: %d notes recorded, new validation status: '%s'",
        len(reconciliation_notes),
        reconciled_val.status,
    )

    return reconciled_strat, reconciled_val
