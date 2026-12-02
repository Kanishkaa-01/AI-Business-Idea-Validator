import React, { useState, useEffect } from 'react';
import { Link, useParams } from 'react-router-dom';
import AnalysisResult from '../components/AnalysisResult';
import { useAnalysis } from '../context/AnalysisContext';
import { getAnalysisById } from '../services/api';
import { formatCurrencyAmount } from '../utils/currency';
import { ArrowLeft, FileQuestion, Loader2, Coins, MapPin, Tag, Building2, AlertCircle } from 'lucide-react';

export default function Analysis() {
  const { id } = useParams();
  const { currentAnalysis, currentIdea, loading: contextLoading } = useAnalysis();

  const [savedData, setSavedData] = useState(null);
  const [savedLoading, setSavedLoading] = useState(false);
  const [savedError, setSavedError] = useState(null);

  useEffect(() => {
    if (id) {
      let isMounted = true;
      setSavedLoading(true);
      setSavedError(null);

      getAnalysisById(id)
        .then((data) => {
          if (isMounted) setSavedData(data);
        })
        .catch((err) => {
          if (isMounted) setSavedError(err.message || `Failed to load saved analysis report #${id}.`);
        })
        .finally(() => {
          if (isMounted) setSavedLoading(false);
        });

      return () => {
        isMounted = false;
      };
    } else {
      setSavedData(null);
      setSavedError(null);
    }
  }, [id]);

  if (id ? savedLoading : contextLoading) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <div className="bg-white border border-slate-200 rounded-xl p-10 shadow-sm">
          <Loader2 className="h-8 w-8 animate-spin text-blue-600 mx-auto mb-4" />
          <h2 className="text-xl font-bold text-slate-900 mb-2">
            {id ? `Loading Saved Evaluation #${id}...` : 'Evaluating Business Idea...'}
          </h2>
          <p className="text-sm text-slate-600 max-w-md mx-auto">
            {id
              ? 'Retrieving structured evaluation metrics, competitor matrix, and SWOT report from database.'
              : 'Generating structured viability scoring, competitor scout, SWOT matrix, and risk mitigation plan.'}
          </p>
        </div>
      </div>
    );
  }

  if (id && savedError) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <div className="bg-white border border-slate-200 rounded-xl p-10 shadow-sm">
          <div className="w-12 h-12 rounded-lg bg-rose-50 text-rose-600 flex items-center justify-center mx-auto mb-4">
            <AlertCircle className="h-6 w-6" />
          </div>
          <h2 className="text-xl font-bold text-slate-900 mb-2">Evaluation Report Not Found</h2>
          <p className="text-sm text-slate-600 max-w-md mx-auto mb-6">{savedError}</p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link
              to="/history"
              className="px-5 py-2.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition"
            >
              Back to History
            </Link>
            <Link
              to="/"
              className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition"
            >
              Validate New Idea
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const activeAnalysis = id ? savedData : currentAnalysis;
  const activeIdea = id ? savedData?.idea : currentIdea;

  if (!activeAnalysis) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-16 text-center">
        <div className="bg-white border border-slate-200 rounded-xl p-10 shadow-sm">
          <div className="w-12 h-12 rounded-lg bg-slate-100 text-slate-500 flex items-center justify-center mx-auto mb-4">
            <FileQuestion className="h-6 w-6" />
          </div>
          <h2 className="text-xl font-bold text-slate-900 mb-2">No Evaluation Data Available</h2>
          <p className="text-sm text-slate-600 max-w-md mx-auto mb-6">
            Please submit a business idea from the home page or select a previously saved evaluation from history.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link
              to="/"
              className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition"
            >
              Submit Business Idea
            </Link>
            <Link
              to="/history"
              className="px-5 py-2.5 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition"
            >
              Browse History
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const title = activeIdea?.title || 'Business Idea Evaluation';
  const industry = activeIdea?.industry || 'Startup Concept';
  const market = activeIdea?.target_market || 'Target Market';
  const businessType = activeIdea?.business_type || 'Business Model';
  const currency = activeIdea?.currency || activeAnalysis?.currency || activeAnalysis?.financial_details?.currency || 'INR';
  const formattedBudget = activeIdea?.estimated_budget != null
    ? formatCurrencyAmount(activeIdea.estimated_budget, currency)
    : null;

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Report Header Card */}
      <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <Link
            to={id ? "/history" : "/"}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 hover:text-blue-800 transition"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            {id ? 'Back to History' : 'Back to Idea Submission'}
          </Link>
          {id && (
            <span className="text-xs px-2.5 py-1 rounded-md bg-slate-100 text-slate-700 font-mono font-medium self-start sm:self-auto">
              Report #{id}
            </span>
          )}
        </div>

        <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight mb-4">
          {title}
        </h1>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs px-3 py-1 rounded-lg bg-blue-50 text-blue-700 font-medium flex items-center gap-1.5">
            <Building2 className="h-3.5 w-3.5" /> {industry}
          </span>
          <span className="text-xs px-3 py-1 rounded-lg bg-slate-100 text-slate-700 font-medium flex items-center gap-1.5">
            <MapPin className="h-3.5 w-3.5" /> {market}
          </span>
          <span className="text-xs px-3 py-1 rounded-lg bg-slate-100 text-slate-700 font-medium flex items-center gap-1.5">
            <Tag className="h-3.5 w-3.5" /> {businessType}
          </span>
          {formattedBudget && (
            <span className="text-xs px-3 py-1 rounded-lg bg-emerald-50 text-emerald-700 font-medium flex items-center gap-1.5">
              <Coins className="h-3.5 w-3.5" /> Budget: {formattedBudget}
            </span>
          )}
        </div>
      </div>

      {/* Structured Analysis Results */}
      <AnalysisResult
        data={activeAnalysis}
        analysisId={id ? Number(id) : activeAnalysis?.analysis_id}
      />
    </div>
  );
}
