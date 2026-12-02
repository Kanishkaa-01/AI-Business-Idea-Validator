import React from 'react';
import {
  Coins,
  TrendingUp,
  Percent,
  Calendar,
  Layers,
  Tag,
  ShieldCheck,
  AlertCircle,
  FileSpreadsheet
} from 'lucide-react';
import { formatCurrencyAmount, getCurrencySymbol } from '../utils/currency';

export default function FinancialDetailsCard({ financialDetails }) {
  if (!financialDetails) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <div className="flex items-center gap-2 text-slate-500 text-xs">
          <Coins className="h-4 w-4 text-slate-400 shrink-0" />
          <span>Financial feasibility breakdown unavailable for this saved analysis.</span>
        </div>
      </div>
    );
  }

  const {
    currency = 'INR',
    initial_budget,
    budget_adequacy,
    startup_costs_estimate,
    recurring_monthly_costs_estimate,
    break_even_units_or_users,
    break_even_timeframe_months,
    gross_margin_estimate,
    feasibility_assessment,
    revenue_streams = [],
    pricing_assumptions = [],
    cost_control_measures = [],
    assumptions = [],
    financial_uncertainties = []
  } = financialDetails;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      {/* Header */}
      <div className="border-b border-slate-200 pb-4 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
            Capital & Unit Economics
          </span>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <Coins className="h-5 w-5 text-blue-600" /> Financial Feasibility & Unit Economics
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Deterministic financial modeling of capital requirements, unit profitability, and estimated runway.
          </p>
        </div>

        {currency && (
          <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-200 self-start sm:self-auto font-mono">
            Currency: {currency} ({getCurrencySymbol(currency)})
          </span>
        )}
      </div>

      {/* Key Financial Metrics Cards Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5 mb-6">
        {/* Initial Budget */}
        <div className="bg-slate-50/70 border border-slate-200 rounded-lg p-3.5 text-center">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
            Initial Capital
          </span>
          <span className="text-lg sm:text-xl font-extrabold text-slate-900 block tracking-tight">
            {formatCurrencyAmount(initial_budget, currency)}
          </span>
          <span className="text-[10px] text-slate-500 block mt-0.5">Founder Allocated</span>
        </div>

        {/* Startup Costs */}
        <div className="bg-slate-50/70 border border-slate-200 rounded-lg p-3.5 text-center">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
            Est. Startup CapEx
          </span>
          <span className="text-lg sm:text-xl font-extrabold text-blue-700 block tracking-tight">
            {formatCurrencyAmount(startup_costs_estimate, currency)}
          </span>
          <span className="text-[10px] text-slate-500 block mt-0.5">One-time setup</span>
        </div>

        {/* Monthly Burn */}
        <div className="bg-slate-50/70 border border-slate-200 rounded-lg p-3.5 text-center">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
            Est. Monthly OpEx
          </span>
          <span className="text-lg sm:text-xl font-extrabold text-amber-700 block tracking-tight">
            {formatCurrencyAmount(recurring_monthly_costs_estimate, currency)}
          </span>
          <span className="text-[10px] text-slate-500 block mt-0.5">Recurring burn / mo</span>
        </div>

        {/* Break-Even Target */}
        <div className="bg-slate-50/70 border border-slate-200 rounded-lg p-3.5 text-center">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
            Break-Even Point
          </span>
          <span className="text-lg sm:text-xl font-extrabold text-slate-900 block tracking-tight flex items-center justify-center gap-1">
            <Calendar className="h-4 w-4 text-slate-500" />
            {break_even_timeframe_months ? `${break_even_timeframe_months} Mo` : '—'}
          </span>
          <span className="text-[10px] text-slate-500 block mt-0.5">
            {break_even_units_or_users ? `~${break_even_units_or_users} units / users` : 'Target timeframe'}
          </span>
        </div>

        {/* Gross Margin */}
        <div className="bg-slate-50/70 border border-slate-200 rounded-lg p-3.5 text-center col-span-2 sm:col-span-1">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block mb-1">
            Est. Gross Margin
          </span>
          <span className="text-lg sm:text-xl font-extrabold text-emerald-700 block tracking-tight flex items-center justify-center gap-0.5">
            <Percent className="h-4 w-4 text-emerald-600" />
            {gross_margin_estimate !== undefined && gross_margin_estimate !== null
              ? `${Number(gross_margin_estimate).toFixed(1)}%`
              : '—'}
          </span>
          <span className="text-[10px] text-slate-500 block mt-0.5">Contribution margin</span>
        </div>
      </div>

      {/* Budget Adequacy & Feasibility Callout */}
      {(budget_adequacy || feasibility_assessment) && (
        <div className="bg-blue-50/60 border border-blue-200 rounded-xl p-4 sm:p-5 mb-6 space-y-2">
          {budget_adequacy && (
            <div>
              <span className="text-xs font-bold text-blue-900 uppercase tracking-wider flex items-center gap-1.5 mb-1">
                <ShieldCheck className="h-4 w-4 text-blue-700" /> Budget Adequacy Assessment
              </span>
              <p className="text-xs sm:text-sm text-slate-800 leading-relaxed">
                {budget_adequacy}
              </p>
            </div>
          )}

          {feasibility_assessment && (
            <div className="pt-2 border-t border-blue-200/70">
              <span className="text-xs font-bold text-blue-900 uppercase tracking-wider flex items-center gap-1.5 mb-1">
                <TrendingUp className="h-4 w-4 text-blue-700" /> Feasibility Synthesis
              </span>
              <p className="text-xs sm:text-sm text-slate-700 leading-relaxed">
                {feasibility_assessment}
              </p>
            </div>
          )}
        </div>
      )}

      {/* Revenue Streams & Pricing Assumptions Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        {/* Revenue Streams */}
        <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2.5">
            <Layers className="h-4 w-4 text-emerald-600" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Revenue & Monetization Streams
            </h3>
          </div>

          {revenue_streams.length === 0 ? (
            <p className="text-xs text-slate-500 italic">No specific revenue streams documented.</p>
          ) : (
            <ul className="space-y-1.5">
              {revenue_streams.map((stream, sIdx) => (
                <li key={sIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                  <span className="text-emerald-600 mt-0.5 shrink-0">•</span>
                  <span>{stream}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Pricing Assumptions */}
        <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2.5">
            <Tag className="h-4 w-4 text-blue-600" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Pricing Structure Assumptions
            </h3>
          </div>

          {pricing_assumptions.length === 0 ? (
            <p className="text-xs text-slate-500 italic">No pricing model assumptions specified.</p>
          ) : (
            <ul className="space-y-1.5">
              {pricing_assumptions.map((p, pIdx) => (
                <li key={pIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                  <span className="text-blue-600 mt-0.5 shrink-0">•</span>
                  <span>{p}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Cost Control & Explicit Assumptions Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        {/* Cost Control Measures */}
        <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2.5">
            <ShieldCheck className="h-4 w-4 text-teal-600" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Cost Control & Capital Conservation
            </h3>
          </div>

          {cost_control_measures.length === 0 ? (
            <p className="text-xs text-slate-500 italic">Standard operational controls apply.</p>
          ) : (
            <ul className="space-y-1.5">
              {cost_control_measures.map((cc, cIdx) => (
                <li key={cIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                  <span className="text-teal-600 mt-0.5 shrink-0">•</span>
                  <span>{cc}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Explicit Modeling Assumptions */}
        <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2.5">
            <FileSpreadsheet className="h-4 w-4 text-slate-600" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Explicit Modeling Assumptions
            </h3>
          </div>

          {assumptions.length === 0 ? (
            <p className="text-xs text-slate-500 italic">Standard market benchmarks assumed.</p>
          ) : (
            <ul className="space-y-1.5">
              {assumptions.map((a, aIdx) => (
                <li key={aIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                  <span className="text-slate-500 mt-0.5 shrink-0">•</span>
                  <span>{a}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Financial Uncertainties if any */}
      {financial_uncertainties.length > 0 && (
        <div className="mb-6 p-4 rounded-lg bg-amber-50/50 border border-amber-200/80">
          <span className="text-xs font-bold text-amber-900 uppercase tracking-wider flex items-center gap-1.5 mb-2">
            <AlertCircle className="h-4 w-4 text-amber-700" /> Financial Uncertainties & Sensitivity Factors
          </span>
          <ul className="space-y-1">
            {financial_uncertainties.map((u, uIdx) => (
              <li key={uIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                <span className="text-amber-600 mt-0.5 shrink-0">•</span>
                <span>{u}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Mandatory Disclaimer Note */}
      <div className="pt-4 border-t border-slate-200 text-center">
        <p className="text-xs text-slate-500 italic">
          Projections are deterministic estimates based on stated assumptions.
        </p>
      </div>
    </div>
  );
}
