import React from 'react';
import { AlertOctagon, Wrench } from 'lucide-react';

export default function RiskCard({ risks }) {
  if (!risks || risks.length === 0) return null;

  const getSeverityStyle = (sev) => {
    const s = (sev || '').toLowerCase();
    if (s.includes('crit')) return 'bg-rose-50 text-rose-700 border-rose-200';
    if (s.includes('high')) return 'bg-orange-50 text-orange-700 border-orange-200';
    if (s.includes('med')) return 'bg-amber-50 text-amber-700 border-amber-200';
    return 'bg-slate-100 text-slate-700 border-slate-200';
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      <div className="border-b border-slate-200 pb-4 mb-6">
        <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
          Risk Management
        </span>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">
          Risk Factors & Mitigation Strategies
        </h2>
        <p className="text-xs text-slate-500 mt-1">
          Anticipated business hurdles, operational friction points, and founder countermeasures.
        </p>
      </div>

      <div className="space-y-3.5">
        {risks.map((item, idx) => {
          const badgeClass = getSeverityStyle(item.severity);
          return (
            <div
              key={idx}
              className="rounded-lg border border-slate-200 bg-white p-4 space-y-2.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 uppercase tracking-wider">
                  {item.category}
                </span>
                <span className={`text-[11px] font-bold px-2 py-0.5 rounded-md border ${badgeClass}`}>
                  {item.severity} Severity
                </span>
              </div>

              <div>
                <p className="text-sm font-semibold text-slate-900 flex items-start gap-2">
                  <AlertOctagon className="h-4 w-4 text-rose-600 shrink-0 mt-0.5" />
                  <span>{item.risk}</span>
                </p>
              </div>

              <div className="bg-slate-50 rounded-lg p-3 border border-slate-200 flex items-start gap-2.5">
                <Wrench className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                <div className="text-xs">
                  <span className="font-semibold text-emerald-800 block mb-0.5">Mitigation Action:</span>
                  <p className="text-slate-700 leading-relaxed">{item.mitigation}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
