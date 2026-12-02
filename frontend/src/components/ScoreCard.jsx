import React from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, CartesianGrid } from 'recharts';
import { TrendingUp, ShieldCheck, AlertCircle, AlertTriangle, ShieldAlert } from 'lucide-react';

const VERDICT_CONFIG = {
  'High Potential': {
    bg: 'bg-emerald-50 border-emerald-200 text-emerald-800',
    tag: 'High Commercial Viability (80.0–100.0)',
    icon: ShieldCheck
  },
  'Moderate Potential': {
    bg: 'bg-blue-50 border-blue-200 text-blue-800',
    tag: 'Viable with Strategic Execution (65.0–79.9)',
    icon: TrendingUp
  },
  'Needs Improvement': {
    bg: 'bg-amber-50 border-amber-200 text-amber-800',
    tag: 'Model Requires Strategic Pivots (50.0–64.9)',
    icon: AlertCircle
  },
  'Low Potential': {
    bg: 'bg-rose-50 border-rose-200 text-rose-800',
    tag: 'High Market Barriers / Low Viability (0.0–49.9)',
    icon: ShieldAlert
  }
};

export default function ScoreCard({ viabilityScores, verdict }) {
  if (!viabilityScores) return null;

  const verdictConfig = VERDICT_CONFIG[verdict] || VERDICT_CONFIG['Low Potential'];
  const VerdictIcon = verdictConfig.icon;

  const rawOverall = Number(viabilityScores.overall_score || 0);
  const overallScoreDisplay = rawOverall.toFixed(1);

  const riskScore = Math.round(viabilityScores.risk_level || 0);
  const compAdvScore = Math.round(
    viabilityScores.competitive_advantage !== undefined && viabilityScores.competitive_advantage !== null
      ? viabilityScores.competitive_advantage
      : viabilityScores.competition || 0
  );

  const getRiskColor = (risk) => {
    if (risk >= 80) return '#dc2626';
    if (risk >= 60) return '#ea580c';
    if (risk >= 30) return '#d97706';
    return '#16a34a';
  };

  const getRiskBadge = (risk) => {
    if (risk >= 80) return { label: 'Very High Risk', style: 'bg-rose-50 text-rose-700 border-rose-200', icon: ShieldAlert };
    if (risk >= 60) return { label: 'High Risk', style: 'bg-orange-50 text-orange-700 border-orange-200', icon: AlertTriangle };
    if (risk >= 30) return { label: 'Moderate Risk', style: 'bg-amber-50 text-amber-700 border-amber-200', icon: AlertCircle };
    return { label: 'Low Risk', style: 'bg-emerald-50 text-emerald-700 border-emerald-200', icon: ShieldCheck };
  };

  const riskBadge = getRiskBadge(riskScore);
  const RiskBadgeIcon = riskBadge.icon;

  const chartData = [
    { name: 'Market Potential', score: Math.round(viabilityScores.market_potential || 0), fill: '#2563eb', isRisk: false },
    { name: 'Innovation', score: Math.round(viabilityScores.innovation || 0), fill: '#6366f1', isRisk: false },
    { name: 'Competitive Advantage', score: compAdvScore, fill: '#0ea5e9', isRisk: false },
    { name: 'Financial Feasibility', score: Math.round(viabilityScores.financial_feasibility || 0), fill: '#10b981', isRisk: false },
    { name: 'Growth Potential', score: Math.round(viabilityScores.growth_potential || 0), fill: '#14b8a6', isRisk: false },
    { name: 'Risk Level', score: riskScore, fill: getRiskColor(riskScore), isRisk: true }
  ];

  const CustomTooltip = ({ active, payload }) => {
    if (active && payload && payload.length) {
      const item = payload[0].payload;
      return (
        <div className="bg-white border border-slate-200 p-3 rounded-lg shadow-md text-xs max-w-xs">
          <div className="flex items-center justify-between gap-3 mb-1">
            <span className="font-bold text-slate-900">{item.name}</span>
            <span className="font-extrabold px-1.5 py-0.5 rounded text-[11px]" style={{ backgroundColor: `${item.fill}15`, color: item.fill }}>
              {item.score} / 100
            </span>
          </div>
          <div className="text-[11px] text-slate-600 mt-1">
            {item.isRisk ? (
              <span className="text-amber-700 font-medium">
                {item.score}/100 — {riskBadge.label} (Inverse Metric: Lower is safer, contribution: {100 - item.score})
              </span>
            ) : (
              <span className="text-emerald-700 font-medium">
                Direct Metric: Higher score indicates stronger viability
              </span>
            )}
          </div>
        </div>
      );
    }
    return null;
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      {/* Header & Verdict */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 pb-5 mb-6">
        <div>
          <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
            Quantitative Assessment
          </span>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">
            Viability & Feasibility Breakdown
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Deterministic composite score calculated across six indicators (Higher is better, except Risk Level where lower is safer).
          </p>
        </div>

        <div className={`flex items-center gap-3 px-4 py-3 rounded-xl border ${verdictConfig.bg} shrink-0`}>
          <VerdictIcon className="h-6 w-6 shrink-0" />
          <div>
            <span className="block text-[10px] uppercase tracking-wider font-bold opacity-80">
              AI Verdict
            </span>
            <span className="text-base font-extrabold tracking-tight block">
              {verdict || 'Evaluation Complete'}
            </span>
            <span className="block text-[10px] opacity-90">
              {verdictConfig.tag}
            </span>
          </div>
        </div>
      </div>

      {/* Main Grid: Overall Score & Bar Chart */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
        {/* Score Overview Card */}
        <div className="lg:col-span-4 flex flex-col items-center justify-center p-6 rounded-xl bg-slate-50 border border-slate-200 text-center">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-600 mb-3">
            Overall Viability Score
          </span>

          <div className="w-32 h-32 rounded-full border-4 border-slate-200 bg-white flex items-center justify-center shadow-sm mb-3">
            <div className="text-center">
              <span className="text-4xl font-extrabold tracking-tight text-slate-900">
                {overallScoreDisplay}
              </span>
              <span className="text-xs text-slate-500 font-medium block">/ 100</span>
            </div>
          </div>

          <p className="text-xs text-slate-600 max-w-xs leading-relaxed">
            Equal-weighted average of 5 positive factors plus inverted risk (100 - Risk Level), rounded to 1 decimal place.
          </p>
        </div>

        {/* Recharts Bar Chart */}
        <div className="lg:col-span-8">
          <div className="flex items-center justify-between gap-2 mb-2">
            <h3 className="text-xs font-bold text-slate-700 uppercase tracking-wider">
              Viability Dimensions (0 - 100 Scale)
            </h3>
            <span className="text-[11px] text-slate-500">
              Higher is better (except Risk Level)
            </span>
          </div>

          <div className="h-72 w-full bg-white rounded-lg p-2 border border-slate-200">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={chartData}
                layout="vertical"
                margin={{ top: 10, right: 30, left: 10, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  stroke="#64748b"
                  tick={{ fill: '#64748b', fontSize: 11 }}
                  tickLine={false}
                />
                <YAxis
                  dataKey="name"
                  type="category"
                  stroke="#64748b"
                  tick={{ fill: '#1e293b', fontSize: 11, fontWeight: 500 }}
                  tickLine={false}
                  width={155}
                />
                <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(0, 0, 0, 0.03)' }} />
                <Bar dataKey="score" radius={[0, 4, 4, 0]}>
                  {chartData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Dimensional Cards Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mt-6 pt-5 border-t border-slate-200">
        {chartData.map((item, idx) => {
          if (item.isRisk) {
            return (
              <div
                key={idx}
                className="bg-amber-50/50 p-3 rounded-lg border border-amber-200 text-center"
              >
                <span className="text-[11px] text-amber-900 font-semibold block truncate" title={item.name}>
                  {item.name}
                </span>
                <span className="text-xs sm:text-sm font-bold text-amber-900 mt-1 block tracking-tight">
                  {item.score}/100 — {riskBadge.label}
                </span>
                <div className="mt-1 flex items-center justify-center">
                  <span className={`inline-flex items-center gap-1 text-[10px] font-bold px-1.5 py-0.5 rounded border ${riskBadge.style}`}>
                    <RiskBadgeIcon className="h-2.5 w-2.5" />
                    {riskBadge.label}
                  </span>
                </div>
                <span className="text-[10px] text-slate-500 block mt-1">Lower is safer</span>
              </div>
            );
          }

          return (
            <div
              key={idx}
              className="bg-slate-50 p-3 rounded-lg border border-slate-200 text-center"
            >
              <span className="text-[11px] text-slate-600 font-medium block truncate" title={item.name}>
                {item.name}
              </span>
              <span className="text-xl font-bold text-slate-900 mt-1 block">
                {item.score}
                <span className="text-xs text-slate-500 font-normal">/100</span>
              </span>
              <div className="mt-1 flex items-center justify-center">
                <span className="text-[10px] text-blue-700 bg-blue-50 border border-blue-100 px-1.5 py-0.5 rounded font-medium">
                  Higher is better
                </span>
              </div>
              <span className="text-[10px] text-slate-500 block mt-1">Viability Factor</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
