import React from 'react';
import {
  Search,
  Users,
  Coins,
  AlertTriangle,
  Compass,
  CheckCircle2,
  Clock,
  Loader2,
  XCircle,
  MinusCircle,
  Info,
  Layers
} from 'lucide-react';

const SPECIALIST_AGENTS = [
  {
    key: 'market_research',
    title: 'Market Research',
    role: 'Audience & Demand Signals',
    icon: Search,
    iconColor: 'text-blue-600',
    iconBg: 'bg-blue-50'
  },
  {
    key: 'competitor_analysis',
    title: 'Competitor Analysis',
    role: 'Market Providers & Differentiation',
    icon: Users,
    iconColor: 'text-indigo-600',
    iconBg: 'bg-indigo-50'
  },
  {
    key: 'financial_feasibility',
    title: 'Financial Feasibility',
    role: 'Unit Economics & Runway',
    icon: Coins,
    iconColor: 'text-emerald-600',
    iconBg: 'bg-emerald-50'
  },
  {
    key: 'risk_assessment',
    title: 'Risk Assessment',
    role: 'Hazard Scoring & Mitigation',
    icon: AlertTriangle,
    iconColor: 'text-rose-600',
    iconBg: 'bg-rose-50'
  },
  {
    key: 'strategy_swot',
    title: 'Strategy & SWOT',
    role: 'Synthesis & Action Milestones',
    icon: Compass,
    iconColor: 'text-amber-600',
    iconBg: 'bg-amber-50'
  },
  {
    key: 'validation',
    title: 'Validation & Consistency',
    role: 'Cross-Agent Fact Reconciliation',
    icon: CheckCircle2,
    iconColor: 'text-teal-600',
    iconBg: 'bg-teal-50'
  }
];

const STATUS_CONFIG = {
  completed: {
    label: 'Completed',
    style: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    icon: CheckCircle2,
    iconStyle: 'text-emerald-600'
  },
  running: {
    label: 'Running',
    style: 'bg-blue-50 text-blue-800 border-blue-200',
    icon: Loader2,
    iconStyle: 'text-blue-600 animate-spin'
  },
  pending: {
    label: 'Pending',
    style: 'bg-slate-100 text-slate-700 border-slate-200',
    icon: Clock,
    iconStyle: 'text-slate-400'
  },
  failed: {
    label: 'Failed',
    style: 'bg-rose-50 text-rose-800 border-rose-200',
    icon: XCircle,
    iconStyle: 'text-rose-600'
  },
  skipped: {
    label: 'Skipped',
    style: 'bg-amber-50 text-amber-800 border-amber-200',
    icon: MinusCircle,
    iconStyle: 'text-amber-600'
  }
};

export default function AgentProgressTracker({ agentStatuses }) {
  if (!agentStatuses || Object.keys(agentStatuses).length === 0) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <div className="flex items-center gap-2 text-slate-500 text-xs">
          <Info className="h-4 w-4 text-slate-400 shrink-0" />
          <span>Execution details unavailable for this saved analysis.</span>
        </div>
      </div>
    );
  }

  // Count execution states
  let completedCount = 0;
  SPECIALIST_AGENTS.forEach((agent) => {
    const raw = agentStatuses[agent.key];
    const statusKey = (raw?.status || 'pending').toLowerCase();
    if (statusKey === 'completed') completedCount += 1;
  });

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      {/* Header */}
      <div className="border-b border-slate-200 pb-4 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <span className="text-xs uppercase tracking-wider font-semibold text-blue-700 block mb-1">
            System Telemetry
          </span>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            <Layers className="h-5 w-5 text-blue-600" /> Multi-Agent Workflow Execution
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            Specialized AI agents independently executed domain validation tasks in a controlled LangGraph pipeline.
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <span className="text-xs font-semibold px-3 py-1 rounded-full bg-blue-50 text-blue-800 border border-blue-200">
            {completedCount} of {SPECIALIST_AGENTS.length} Specialist Agents Completed
          </span>
        </div>
      </div>

      {/* Specialist Agents Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">
        {SPECIALIST_AGENTS.map((agent) => {
          const raw = agentStatuses[agent.key];
          const statusKey = (raw?.status || 'pending').toLowerCase();
          const config = STATUS_CONFIG[statusKey] || STATUS_CONFIG.pending;
          const StatusIcon = config.icon;
          const AgentIcon = agent.icon;

          const durationDisplay =
            raw?.duration_seconds !== undefined && raw?.duration_seconds !== null
              ? `${Number(raw.duration_seconds).toFixed(2)}s`
              : null;

          const message = raw?.message || agent.role;

          return (
            <div
              key={agent.key}
              className="bg-slate-50/70 border border-slate-200 rounded-lg p-4 flex flex-col justify-between hover:border-slate-300 transition"
            >
              <div>
                {/* Agent Header */}
                <div className="flex items-start justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2">
                    <div className={`p-1.5 rounded-md ${agent.iconBg} ${agent.iconColor} border border-slate-200/80`}>
                      <AgentIcon className="h-4 w-4" />
                    </div>
                    <div>
                      <h3 className="text-xs font-bold text-slate-900">{agent.title}</h3>
                      <span className="text-[10px] text-slate-500 block">{agent.role}</span>
                    </div>
                  </div>

                  {/* Status Badge */}
                  <span
                    className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full border ${config.style} shrink-0`}
                  >
                    <StatusIcon className={`h-3 w-3 ${config.iconStyle}`} />
                    {config.label}
                  </span>
                </div>

                {/* Status Message */}
                <p className="text-xs text-slate-600 leading-relaxed mt-2.5">
                  {message}
                </p>

                {/* Error Summary if Failed */}
                {raw?.error_summary && (
                  <div className="mt-2 p-2 rounded bg-rose-50 border border-rose-200 text-[11px] text-rose-700">
                    <span className="font-semibold block">Failure Notice:</span>
                    {raw.error_summary}
                  </div>
                )}
              </div>

              {/* Execution Duration Footer */}
              {durationDisplay && (
                <div className="mt-3 pt-2.5 border-t border-slate-200/80 flex items-center justify-between text-[11px] text-slate-500">
                  <span className="flex items-center gap-1">
                    <Clock className="h-3 w-3 text-slate-400" /> Duration:
                  </span>
                  <span className="font-mono font-medium text-slate-700 bg-white px-1.5 py-0.5 rounded border border-slate-200">
                    {durationDisplay}
                  </span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
