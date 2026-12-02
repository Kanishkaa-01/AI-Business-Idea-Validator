import React from 'react';
import { ShieldCheck, AlertTriangle, TrendingUp, ShieldAlert } from 'lucide-react';

const SECTIONS = [
  {
    title: 'Strengths',
    subtitle: 'Internal Advantages',
    key: 'strengths',
    icon: ShieldCheck,
    color: 'text-emerald-700',
    bg: 'bg-emerald-50/60 border-emerald-200',
    badge: 'bg-emerald-100/80 text-emerald-800',
    dot: 'bg-emerald-600'
  },
  {
    title: 'Weaknesses',
    subtitle: 'Internal Vulnerabilities',
    key: 'weaknesses',
    icon: AlertTriangle,
    color: 'text-amber-700',
    bg: 'bg-amber-50/60 border-amber-200',
    badge: 'bg-amber-100/80 text-amber-800',
    dot: 'bg-amber-600'
  },
  {
    title: 'Opportunities',
    subtitle: 'External Growth Vectors',
    key: 'opportunities',
    icon: TrendingUp,
    color: 'text-blue-700',
    bg: 'bg-blue-50/60 border-blue-200',
    badge: 'bg-blue-100/80 text-blue-800',
    dot: 'bg-blue-600'
  },
  {
    title: 'Threats',
    subtitle: 'External Market Risks',
    key: 'threats',
    icon: ShieldAlert,
    color: 'text-rose-700',
    bg: 'bg-rose-50/60 border-rose-200',
    badge: 'bg-rose-100/80 text-rose-800',
    dot: 'bg-rose-600'
  }
];

export default function SWOTCard({ swot }) {
  if (!swot) return null;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      <div className="border-b border-slate-200 pb-4 mb-6">
        <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
          Strategic Matrix
        </span>
        <h2 className="text-xl font-bold text-slate-900 tracking-tight">
          SWOT Analysis
        </h2>
        <p className="text-xs text-slate-500 mt-1">
          Internal strengths and weaknesses, along with external opportunities and threats.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {SECTIONS.map((sec) => {
          const Icon = sec.icon;
          const items = swot[sec.key] || [];

          return (
            <div
              key={sec.key}
              className={`rounded-lg border p-5 ${sec.bg} flex flex-col justify-between`}
            >
              <div>
                <div className="flex items-center justify-between gap-3 mb-3">
                  <div className="flex items-center gap-2.5">
                    <div className={`p-1.5 rounded-md bg-white border border-slate-200 ${sec.color} shadow-xs`}>
                      <Icon className="h-4 w-4" />
                    </div>
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">{sec.title}</h3>
                      <span className="text-[11px] text-slate-500 block">{sec.subtitle}</span>
                    </div>
                  </div>
                  <span className={`text-[11px] px-2 py-0.5 rounded-full font-medium ${sec.badge}`}>
                    {items.length} {items.length === 1 ? 'item' : 'items'}
                  </span>
                </div>

                {items.length === 0 ? (
                  <p className="text-xs text-slate-500 italic mt-3">No specific {sec.title.toLowerCase()} identified.</p>
                ) : (
                  <ul className="space-y-1.5 mt-3">
                    {items.map((point, pIdx) => (
                      <li key={pIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                        <span className={`h-1.5 w-1.5 rounded-full ${sec.dot} shrink-0 mt-1.5`} />
                        <span>{point}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
