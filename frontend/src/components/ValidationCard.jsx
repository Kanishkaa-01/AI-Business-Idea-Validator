import React from 'react';
import {
  ShieldCheck,
  AlertTriangle,
  ShieldAlert,
  Info,
  CheckCircle2,
  RefreshCw,
  HelpCircle,
  FileWarning
} from 'lucide-react';

const OVERALL_STATUS_CONFIG = {
  passed: {
    title: 'Consistency Audit Passed',
    subtitle: 'Findings reconciled across all specialist agents without critical contradictions.',
    style: 'bg-emerald-50/70 border-emerald-200 text-emerald-900',
    badge: 'bg-emerald-100 text-emerald-800 border-emerald-200',
    icon: ShieldCheck,
    iconColor: 'text-emerald-700'
  },
  passed_with_warnings: {
    title: 'Consistency Audit Passed with Warnings',
    subtitle: 'Findings are broadly coherent, but minor assumptions or data gaps were flagged.',
    style: 'bg-amber-50/70 border-amber-200 text-amber-900',
    badge: 'bg-amber-100 text-amber-800 border-amber-200',
    icon: AlertTriangle,
    iconColor: 'text-amber-700'
  },
  failed: {
    title: 'Consistency Audit Flagged Significant Discrepancies',
    subtitle: 'Critical logic or financial contradictions detected requiring founder revision.',
    style: 'bg-rose-50/70 border-rose-200 text-rose-900',
    badge: 'bg-rose-100 text-rose-800 border-rose-200',
    icon: ShieldAlert,
    iconColor: 'text-rose-700'
  }
};

const SEVERITY_CONFIG = {
  critical: {
    label: 'Critical',
    style: 'bg-rose-50 text-rose-700 border-rose-200',
    icon: ShieldAlert
  },
  warning: {
    label: 'Warning',
    style: 'bg-amber-50 text-amber-700 border-amber-200',
    icon: AlertTriangle
  },
  info: {
    label: 'Notice',
    style: 'bg-blue-50 text-blue-700 border-blue-200',
    icon: Info
  }
};

export default function ValidationCard({ validationSummary }) {
  if (!validationSummary) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <div className="flex items-center gap-2 text-slate-500 text-xs">
          <ShieldCheck className="h-4 w-4 text-slate-400 shrink-0" />
          <span>Validation audit details unavailable for this saved analysis.</span>
        </div>
      </div>
    );
  }

  const {
    status = 'passed',
    contradictions_detected = [],
    unsupported_claims = [],
    missing_evidence_warnings = [],
    reconciliation_notes = [],
    remaining_limitations = []
  } = validationSummary;

  const statusKey = (status || 'passed').toLowerCase();
  const overallConfig = OVERALL_STATUS_CONFIG[statusKey] || OVERALL_STATUS_CONFIG.passed;
  const OverallIcon = overallConfig.icon;

  const allIssues = [
    ...contradictions_detected.map((i) => ({ ...i, issueType: 'Contradiction' })),
    ...unsupported_claims.map((i) => ({ ...i, issueType: 'Unsupported Claim' })),
    ...missing_evidence_warnings.map((i) => ({ ...i, issueType: 'Evidence Gap' }))
  ];

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      <div className="border-b border-slate-200 pb-4 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
            Quality Assurance & Alignment
          </span>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <CheckCircle2 className="h-5 w-5 text-blue-600" /> Validation & Consistency Audit
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Automated verification pass ensuring qualitative, quantitative, and factual alignment across agent outputs.
          </p>
        </div>

        <span
          className={`text-xs font-bold px-3 py-1 rounded-full border ${overallConfig.badge} self-start sm:self-auto flex items-center gap-1.5`}
        >
          <OverallIcon className="h-3.5 w-3.5" />
          {overallConfig.title}
        </span>
      </div>

      {/* Status Callout Banner */}
      <div className={`p-4 rounded-xl border mb-6 flex items-start gap-3 ${overallConfig.style}`}>
        <OverallIcon className={`h-5 w-5 shrink-0 mt-0.5 ${overallConfig.iconColor}`} />
        <div>
          <h3 className="text-sm font-bold tracking-tight">{overallConfig.title}</h3>
          <p className="text-xs leading-relaxed opacity-90 mt-0.5">
            {overallConfig.subtitle}
          </p>
        </div>
      </div>

      {/* Flagged Issues List */}
      {allIssues.length > 0 && (
        <div className="mb-6">
          <div className="flex items-center gap-2 mb-3">
            <FileWarning className="h-4 w-4 text-amber-600" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Flagged Issues & Verification Alerts ({allIssues.length})
            </h3>
          </div>

          <div className="space-y-3">
            {allIssues.map((issue, idx) => {
              const sevKey = (issue.severity || 'warning').toLowerCase();
              const sevConfig = SEVERITY_CONFIG[sevKey] || SEVERITY_CONFIG.warning;
              const SevIcon = sevConfig.icon;

              return (
                <div
                  key={idx}
                  className="bg-slate-50/70 border border-slate-200 rounded-lg p-4 space-y-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      {issue.issue_id && (
                        <span className="text-[11px] font-mono font-bold px-2 py-0.5 rounded bg-slate-200/70 text-slate-700">
                          {issue.issue_id}
                        </span>
                      )}
                      <span className="text-xs font-bold text-slate-900">
                        {issue.affected_section || 'General'}
                      </span>
                      <span className="text-[11px] text-slate-500">
                        • {issue.issueType}
                      </span>
                    </div>

                    <span
                      className={`inline-flex items-center gap-1 text-[10px] font-bold px-2 py-0.5 rounded border uppercase tracking-wider ${sevConfig.style}`}
                    >
                      <SevIcon className="h-3 w-3" />
                      {sevConfig.label}
                    </span>
                  </div>

                  <p className="text-xs text-slate-700 leading-relaxed">
                    {issue.description}
                  </p>

                  {issue.suggested_correction && (
                    <div className="bg-white rounded p-2.5 border border-slate-200 text-xs text-slate-700">
                      <span className="font-semibold text-emerald-800 block mb-0.5">
                        Recommended Reconciliation:
                      </span>
                      <p className="leading-relaxed">{issue.suggested_correction}</p>
                    </div>
                  )}

                  {issue.supporting_reason && (
                    <p className="text-[11px] text-slate-500 italic">
                      Rationale: {issue.supporting_reason}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Two Column Section: Reconciliation Notes & Limitations */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Reconciliation Notes */}
        <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2.5">
            <RefreshCw className="h-3.5 w-3.5 text-blue-600" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Automated Reconciliations ({reconciliation_notes.length})
            </h3>
          </div>

          {reconciliation_notes.length === 0 ? (
            <p className="text-xs text-slate-500 italic">
              No automated reconciliations were required; initial outputs maintained internal harmony.
            </p>
          ) : (
            <ul className="space-y-1.5">
              {reconciliation_notes.map((note, nIdx) => (
                <li key={nIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                  <span className="text-blue-500 mt-0.5 shrink-0">•</span>
                  <span>{note}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Remaining Limitations */}
        <div className="bg-slate-50/60 border border-slate-200 rounded-lg p-4">
          <div className="flex items-center gap-2 mb-2.5">
            <HelpCircle className="h-3.5 w-3.5 text-amber-600" />
            <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Remaining Limitations & Scope
            </h3>
          </div>

          {remaining_limitations.length === 0 ? (
            <p className="text-xs text-slate-500 italic">
              No persistent edge case limitations reported.
            </p>
          ) : (
            <ul className="space-y-1.5">
              {remaining_limitations.map((lim, lIdx) => (
                <li key={lIdx} className="text-xs text-slate-700 flex items-start gap-2 leading-relaxed">
                  <span className="text-amber-500 mt-0.5 shrink-0">•</span>
                  <span>{lim}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
