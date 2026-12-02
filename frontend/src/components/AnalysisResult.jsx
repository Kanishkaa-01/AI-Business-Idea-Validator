import React from 'react';
import ScoreCard from './ScoreCard';
import SWOTCard from './SWOTCard';
import CompetitorCard from './CompetitorCard';
import RiskCard from './RiskCard';
import AgentProgressTracker from './AgentProgressTracker';
import EvidenceCard from './EvidenceCard';
import ValidationCard from './ValidationCard';
import FinancialDetailsCard from './FinancialDetailsCard';
import { FileText, Target, Lightbulb, TrendingUp, Briefcase, Layers, Compass, Users } from 'lucide-react';

export default function AnalysisResult({ data, analysisId }) {
  if (!data) return null;

  const effectiveAnalysisId = analysisId || data?.analysis_id;
  const {
    business_analysis,
    competitors,
    swot,
    risks,
    viability_scores,
    verdict,
    recommendations,
    agent_statuses,
    sources,
    validation_summary,
    financial_details
  } = data;

  return (
    <div className="space-y-6">
      {/* 1. Multi-Agent Workflow Execution Telemetry */}
      <AgentProgressTracker agentStatuses={agent_statuses} />

      {/* 2. Viability Scores & Verdict Section */}
      <ScoreCard viabilityScores={viability_scores} verdict={verdict} />

      {/* 3. Validation & Consistency Audit */}
      <ValidationCard validationSummary={validation_summary} />

      {/* 4. Business Overview Card */}
      {business_analysis && (
        <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
          <div className="border-b border-slate-200 pb-4 mb-6">
            <span className="text-xs uppercase font-semibold text-blue-700 tracking-wider block mb-1">
              Strategic Foundation
            </span>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">
              Business Model & Opportunity Overview
            </h2>
          </div>

          {/* Executive Summary Callout */}
          <div className="bg-blue-50/70 border border-blue-200/80 rounded-lg p-5 mb-6">
            <h3 className="text-xs font-bold text-blue-900 uppercase tracking-wider mb-2 flex items-center gap-2">
              <FileText className="h-4 w-4 text-blue-700" /> Executive Summary
            </h3>
            <p className="text-sm text-slate-800 leading-relaxed">
              {business_analysis.summary}
            </p>
          </div>

          {/* Attributes Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
              <span className="text-xs font-bold text-slate-900 flex items-center gap-2 mb-1.5 uppercase tracking-wider">
                <Target className="h-4 w-4 text-rose-600" /> Market Problem
              </span>
              <p className="text-xs text-slate-700 leading-relaxed">
                {business_analysis.problem}
              </p>
            </div>

            <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
              <span className="text-xs font-bold text-slate-900 flex items-center gap-2 mb-1.5 uppercase tracking-wider">
                <Lightbulb className="h-4 w-4 text-emerald-600" /> Proposed Solution
              </span>
              <p className="text-xs text-slate-700 leading-relaxed">
                {business_analysis.proposed_solution}
              </p>
            </div>

            <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
              <span className="text-xs font-bold text-slate-900 flex items-center gap-2 mb-1.5 uppercase tracking-wider">
                <Layers className="h-4 w-4 text-blue-600" /> Unique Value Proposition
              </span>
              <p className="text-xs text-slate-700 leading-relaxed">
                {business_analysis.unique_value_proposition}
              </p>
            </div>

            <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
              <span className="text-xs font-bold text-slate-900 flex items-center gap-2 mb-1.5 uppercase tracking-wider">
                <Users className="h-4 w-4 text-indigo-600" /> Target Customers
              </span>
              <p className="text-xs text-slate-700 leading-relaxed">
                {business_analysis.target_customers}
              </p>
            </div>

            <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
              <span className="text-xs font-bold text-slate-900 flex items-center gap-2 mb-1.5 uppercase tracking-wider">
                <Briefcase className="h-4 w-4 text-teal-600" /> Business & Operational Feasibility
              </span>
              <p className="text-xs text-slate-700 leading-relaxed">
                {business_analysis.business_feasibility}
              </p>
            </div>

            <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
              <span className="text-xs font-bold text-slate-900 flex items-center gap-2 mb-1.5 uppercase tracking-wider">
                <TrendingUp className="h-4 w-4 text-amber-600" /> Market Potential
              </span>
              <p className="text-xs text-slate-700 leading-relaxed">
                {business_analysis.market_potential}
              </p>
            </div>

            <div className="md:col-span-2 bg-slate-50/60 border border-slate-200 rounded-lg p-4">
              <span className="text-xs font-bold text-slate-900 flex items-center gap-2 mb-1.5 uppercase tracking-wider">
                <Compass className="h-4 w-4 text-blue-600" /> Business Opportunities
              </span>
              <p className="text-xs sm:text-sm text-slate-700 leading-relaxed">
                {business_analysis.business_opportunities}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* 5. Financial Feasibility & Unit Economics */}
      <FinancialDetailsCard financialDetails={financial_details} />

      {/* 6. SWOT Matrix */}
      <SWOTCard swot={swot} />

      {/* 7. Competitor Analysis */}
      <CompetitorCard competitors={competitors} />

      {/* 8. Risk Assessment */}
      <RiskCard risks={risks} />

      {/* 9. External Grounding & Evidence Sources */}
      <EvidenceCard sources={sources} />

      {/* 10. Strategic Recommendations */}
      {recommendations && recommendations.length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
          <div className="border-b border-slate-200 pb-4 mb-5">
            <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
              Action Plan
            </span>
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">
              Strategic Recommendations
            </h2>
          </div>

          <div className="space-y-2.5">
            {recommendations.map((rec, rIdx) => (
              <div
                key={rIdx}
                className="flex items-start gap-3 p-3.5 rounded-lg bg-slate-50 border border-slate-200"
              >
                <div className="h-5 w-5 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center font-bold text-xs shrink-0 mt-0.5">
                  {rIdx + 1}
                </div>
                <p className="text-xs sm:text-sm text-slate-700 leading-relaxed">
                  {rec}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
