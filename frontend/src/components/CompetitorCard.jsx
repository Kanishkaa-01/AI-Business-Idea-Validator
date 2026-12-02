import React from 'react';
import { Shield, CheckCircle2, XCircle } from 'lucide-react';

export default function CompetitorCard({ competitors }) {
  if (!competitors || competitors.length === 0) return null;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      <div className="border-b border-slate-200 pb-4 mb-6">
        <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
          Market Intelligence
        </span>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">
          Competitor Landscape
        </h2>
        <p className="text-xs text-slate-500 mt-1">
          Existing alternatives and market providers currently serving this problem space.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {competitors.map((comp, idx) => (
          <div
            key={idx}
            className="bg-slate-50 border border-slate-200 rounded-lg p-4 flex flex-col justify-between"
          >
            <div>
              <div className="flex items-center gap-2 mb-2.5">
                <div className="p-1.5 rounded-md bg-blue-50 text-blue-700 border border-blue-100">
                  <Shield className="h-4 w-4" />
                </div>
                <h3 className="text-sm font-bold text-slate-900">{comp.name}</h3>
              </div>

              <p className="text-xs text-slate-600 leading-relaxed mb-3.5">
                {comp.description}
              </p>

              {/* Strengths */}
              <div className="mb-3">
                <span className="text-[11px] font-semibold text-emerald-700 block mb-1 flex items-center gap-1 uppercase tracking-wider">
                  <CheckCircle2 className="h-3 w-3" /> Strengths
                </span>
                {comp.strengths && comp.strengths.length > 0 ? (
                  <ul className="space-y-1 pl-1">
                    {comp.strengths.map((str, sIdx) => (
                      <li key={sIdx} className="text-[11px] text-slate-700 flex items-start gap-1.5 leading-relaxed">
                        <span className="text-emerald-600 mt-0.5 shrink-0">•</span>
                        <span>{str}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[11px] text-slate-500 italic pl-1">None reported</p>
                )}
              </div>

              {/* Weaknesses */}
              <div>
                <span className="text-[11px] font-semibold text-rose-700 block mb-1 flex items-center gap-1 uppercase tracking-wider">
                  <XCircle className="h-3 w-3" /> Weaknesses
                </span>
                {comp.weaknesses && comp.weaknesses.length > 0 ? (
                  <ul className="space-y-1 pl-1">
                    {comp.weaknesses.map((weak, wIdx) => (
                      <li key={wIdx} className="text-[11px] text-slate-700 flex items-start gap-1.5 leading-relaxed">
                        <span className="text-rose-600 mt-0.5 shrink-0">•</span>
                        <span>{weak}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[11px] text-slate-500 italic pl-1">None reported</p>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
