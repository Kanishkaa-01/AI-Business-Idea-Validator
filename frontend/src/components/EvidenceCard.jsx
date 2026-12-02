import React from 'react';
import { ExternalLink, Globe, CheckCircle2, Lightbulb, AlertCircle, FileText, Calendar, Link2 } from 'lucide-react';

const EVIDENCE_STATUS_CONFIG = {
  verified: {
    label: 'Verified Source',
    style: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    icon: CheckCircle2,
    iconStyle: 'text-emerald-600'
  },
  inferred: {
    label: 'Inferred Signal',
    style: 'bg-blue-50 text-blue-800 border-blue-200',
    icon: Lightbulb,
    iconStyle: 'text-blue-600'
  },
  assumption: {
    label: 'Domain Assumption',
    style: 'bg-amber-50 text-amber-800 border-amber-200',
    icon: AlertCircle,
    iconStyle: 'text-amber-600'
  },
  unverified: {
    label: 'Unverified Reference',
    style: 'bg-slate-100 text-slate-700 border-slate-200',
    icon: FileText,
    iconStyle: 'text-slate-500'
  }
};

/**
 * Validates whether a URL is safe to open in the browser.
 * Rejects javascript:, data:, or malformed protocols.
 */
function isSafeUrl(url) {
  if (!url || typeof url !== 'string') return false;
  const trimmed = url.trim().toLowerCase();
  return trimmed.startsWith('http://') || trimmed.startsWith('https://');
}

/**
 * Extracts a readable domain hostname from a URL safely.
 */
function getDomainName(url) {
  try {
    const parsed = new URL(url);
    return parsed.hostname.replace(/^www\./, '');
  } catch {
    return 'External Source';
  }
}

export default function EvidenceCard({ sources }) {
  const hasSources = Array.isArray(sources) && sources.length > 0;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      <div className="border-b border-slate-200 pb-4 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
            External Grounding & Evidence
          </span>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <Globe className="h-5 w-5 text-blue-600" /> Evidence & Source References
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Curated external citations, market reports, and competitor intelligence backing the analysis.
          </p>
        </div>

        {hasSources && (
          <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 border border-slate-200 self-start sm:self-auto">
            {sources.length} {sources.length === 1 ? 'Source Reference' : 'Source References'}
          </span>
        )}
      </div>

      {!hasSources ? (
        <div className="bg-slate-50 border border-slate-200 rounded-lg p-6 text-center">
          <FileText className="h-7 w-7 text-slate-400 mx-auto mb-2" />
          <h3 className="text-xs font-bold text-slate-800 uppercase tracking-wider mb-1">
            Qualitative Domain Model
          </h3>
          <p className="text-xs sm:text-sm text-slate-600 max-w-lg mx-auto leading-relaxed">
            No external web sources were recorded for this analysis. Findings are grounded in qualitative domain models.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {sources.map((source, idx) => {
            const rawStatus = (source.evidence_status || 'verified').toLowerCase();
            const statusConfig = EVIDENCE_STATUS_CONFIG[rawStatus] || EVIDENCE_STATUS_CONFIG.verified;
            const StatusIcon = statusConfig.icon;
            const safe = isSafeUrl(source.url);
            const domain = safe ? getDomainName(source.url) : 'Source Citation';
            const sourceTypeLabel = (source.source_type || 'web_search').replace(/_/g, ' ');

            return (
              <div
                key={idx}
                className="bg-slate-50/70 border border-slate-200 rounded-lg p-4 flex flex-col justify-between hover:border-slate-300 transition"
              >
                <div>
                  {/* Top Badges */}
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                    <span className="text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-100">
                      {sourceTypeLabel}
                    </span>

                    <span
                      className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full border ${statusConfig.style}`}
                    >
                      <StatusIcon className={`h-3 w-3 ${statusConfig.iconStyle}`} />
                      {statusConfig.label}
                    </span>
                  </div>

                  {/* Title & Link */}
                  <div className="mb-2">
                    {safe ? (
                      <a
                        href={source.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm font-bold text-slate-900 hover:text-blue-600 transition inline-flex items-start gap-1.5 group"
                      >
                        <span className="group-hover:underline">{source.title || domain}</span>
                        <ExternalLink className="h-3.5 w-3.5 text-slate-400 group-hover:text-blue-600 shrink-0 mt-0.5" />
                      </a>
                    ) : (
                      <span className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                        <Link2 className="h-3.5 w-3.5 text-slate-400 shrink-0" />
                        {source.title || 'Referenced Document'}
                      </span>
                    )}
                  </div>

                  {/* Summary Snippet */}
                  {source.relevance_summary && (
                    <p className="text-xs text-slate-600 leading-relaxed mb-3">
                      {source.relevance_summary}
                    </p>
                  )}
                </div>

                {/* Footer Meta: Domain & Date */}
                <div className="pt-2.5 border-t border-slate-200/80 flex items-center justify-between text-[11px] text-slate-500">
                  <span className="font-mono truncate max-w-[180px]" title={source.url}>
                    {domain}
                  </span>
                  {source.publication_date && (
                    <span className="flex items-center gap-1 shrink-0">
                      <Calendar className="h-3 w-3 text-slate-400" />
                      {source.publication_date}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
