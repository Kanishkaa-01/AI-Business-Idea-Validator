import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Clock, Building2, MapPin, Tag, Trash2, ArrowRight, AlertCircle, Loader2, Archive, Award, RefreshCw, Coins } from 'lucide-react';
import { getAnalysisHistory, deleteAnalysis } from '../services/api';

export default function History() {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const navigate = useNavigate();

  const fetchHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getAnalysisHistory();
      setHistory(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Failed to load analysis history from database.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleDelete = async (analysisId, title) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete the analysis report for "${title || 'this business idea'}"?\n\nThis will permanently remove it from the database.`
    );
    if (!confirmed) return;

    setDeletingId(analysisId);
    try {
      await deleteAnalysis(analysisId);
      setHistory((prev) => prev.filter((item) => item.analysis_id !== analysisId));
    } catch (err) {
      alert(`Error deleting record: ${err.message || 'Failed to delete analysis.'}`);
    } finally {
      setDeletingId(null);
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return 'Recently';
    try {
      const d = new Date(dateStr);
      return d.toLocaleDateString('en-US', {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return dateStr;
    }
  };

  const getScoreTheme = (score) => {
    if (score >= 80) return 'bg-emerald-50 text-emerald-800 border-emerald-200';
    if (score >= 65) return 'bg-blue-50 text-blue-800 border-blue-200';
    if (score >= 50) return 'bg-amber-50 text-amber-800 border-amber-200';
    return 'bg-rose-50 text-rose-800 border-rose-200';
  };

  const getVerdictTheme = (verdict) => {
    const v = (verdict || '').toLowerCase();
    if (v.includes('high')) return 'bg-emerald-50 text-emerald-800 border-emerald-200';
    if (v.includes('moderate')) return 'bg-blue-50 text-blue-800 border-blue-200';
    if (v.includes('improvement')) return 'bg-amber-50 text-amber-800 border-amber-200';
    return 'bg-rose-50 text-rose-800 border-rose-200';
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="border-b border-slate-200 pb-5 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs uppercase font-semibold text-blue-700 tracking-wider flex items-center gap-1.5">
              <Clock className="h-3.5 w-3.5" /> Idea Archive
            </span>
            {!loading && history.length > 0 && (
              <span className="text-[11px] px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 font-medium">
                {history.length} {history.length === 1 ? 'idea' : 'ideas'} saved
              </span>
            )}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight">
            Evaluation History
          </h1>
        </div>
      </div>

      {/* Loading State */}
      {loading && (
        <div className="bg-white border border-slate-200 rounded-xl p-12 text-center shadow-sm">
          <Loader2 className="h-8 w-8 animate-spin text-blue-600 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-900 mb-1">Loading Evaluation Archive...</h3>
          <p className="text-xs text-slate-500">Fetching saved startup evaluations from database</p>
        </div>
      )}

      {/* Error State */}
      {!loading && error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-8 text-center">
          <AlertCircle className="h-8 w-8 text-rose-600 mx-auto mb-2" />
          <h3 className="text-base font-bold text-rose-900 mb-1">Failed to Load History</h3>
          <p className="text-xs text-rose-700 max-w-md mx-auto mb-4">{error}</p>
          <button
            onClick={fetchHistory}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition cursor-pointer"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Retry Request
          </button>
        </div>
      )}

      {/* Empty State */}
      {!loading && !error && history.length === 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-10 text-center shadow-sm">
          <Archive className="h-10 w-10 text-slate-400 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-900 mb-1">No Saved Evaluations Found</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto mb-5">
            You haven't evaluated any business ideas yet. Run an evaluation from the home page to save it here.
          </p>
          <button
            onClick={() => navigate('/')}
            className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition"
          >
            Submit an Idea
          </button>
        </div>
      )}

      {/* History Items List */}
      {!loading && !error && history.length > 0 && (
        <div className="space-y-3">
          {history.map((item) => {
            const scoreStyle = getScoreTheme(item.overall_score || 0);
            const verdictStyle = getVerdictTheme(item.verdict);
            const isDeleting = deletingId === item.analysis_id;

            return (
              <div
                key={item.analysis_id}
                className="bg-white hover:border-slate-300 border border-slate-200 rounded-xl p-5 transition shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                {/* Left Info Column */}
                <div className="flex-1 min-w-0 space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className={`text-[11px] px-2.5 py-0.5 rounded-full border font-semibold ${verdictStyle}`}>
                      {item.verdict || 'Evaluation Complete'}
                    </span>
                    <span className="text-[11px] text-slate-500 flex items-center gap-1">
                      <Clock className="h-3 w-3" />
                      {formatDate(item.created_at)}
                    </span>
                  </div>

                  <h3 className="text-base font-bold text-slate-900 truncate">
                    {item.title}
                  </h3>

                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs px-2.5 py-0.5 rounded-md bg-blue-50 text-blue-700 font-medium flex items-center gap-1">
                      <Building2 className="h-3 w-3" /> {item.industry}
                    </span>
                    <span className="text-xs px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-700 font-medium flex items-center gap-1">
                      <MapPin className="h-3 w-3 text-slate-500" /> {item.target_market}
                    </span>
                    <span className="text-xs px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-700 font-medium flex items-center gap-1">
                      <Tag className="h-3 w-3 text-slate-500" /> {item.business_type}
                    </span>
                    {item.currency && (
                      <span className="text-xs px-2.5 py-0.5 rounded-md bg-emerald-50 text-emerald-700 font-medium flex items-center gap-1">
                        <Coins className="h-3 w-3 text-emerald-600" /> {item.currency}
                      </span>
                    )}
                  </div>
                </div>

                {/* Right Metrics & Actions */}
                <div className="flex items-center justify-between sm:justify-end gap-4 shrink-0 border-t sm:border-t-0 border-slate-100 pt-3 sm:pt-0">
                  <div className="text-center sm:text-right pr-2">
                    <div className="text-[10px] uppercase tracking-wider text-slate-500 font-bold mb-0.5">
                      Viability
                    </div>
                    <div className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border font-extrabold text-sm ${scoreStyle}`}>
                      <Award className="h-3.5 w-3.5" />
                      <span>{Math.round(item.overall_score || 0)}</span>
                      <span className="text-[10px] font-normal opacity-70">/ 100</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => handleDelete(item.analysis_id, item.title)}
                      disabled={isDeleting}
                      className="p-2 rounded-lg bg-slate-50 hover:bg-rose-50 border border-slate-200 hover:border-rose-200 text-slate-500 hover:text-rose-600 transition cursor-pointer disabled:opacity-40"
                      title="Delete saved analysis"
                      aria-label="Delete saved analysis"
                    >
                      {isDeleting ? (
                        <Loader2 className="h-4 w-4 animate-spin text-rose-600" />
                      ) : (
                        <Trash2 className="h-4 w-4" />
                      )}
                    </button>

                    <button
                      onClick={() => navigate(`/analysis/${item.analysis_id}`)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition cursor-pointer"
                    >
                      <span>View Report</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
