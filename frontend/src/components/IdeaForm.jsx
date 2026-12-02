import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, Lightbulb, Loader2, AlertTriangle, ChevronDown, Search, Check } from 'lucide-react';
import { analyzeBusinessIdea } from '../services/api';
import { useAnalysis } from '../context/AnalysisContext';
import { SUPPORTED_CURRENCIES, getCurrencySymbol } from '../utils/currency';

const BUSINESS_TYPES = [
  'Subscription',
  'B2C (Business to Consumer)',
  'B2B (Business to Business)',
  'SaaS (Software as a Service)',
  'E-Commerce / Direct-to-Consumer',
  'Marketplace / Platform',
  'Service / Agency',
  'Brick & Mortar / Hybrid'
];

const INDUSTRIES = [
  'Food and Subscription Services',
  'EdTech / Education',
  'FinTech / Financial Services',
  'Healthcare / HealthTech',
  'Sustainability / CleanTech',
  'E-Commerce & Retail',
  'Productivity & AI SaaS',
  'Travel & Hospitality',
  'Logistics & Supply Chain',
  'Other'
];

const INITIAL_FORM = {
  title: '',
  description: '',
  industry: '',
  target_audience: '',
  target_market: '',
  business_type: '',
  currency: 'INR',
  estimated_budget: ''
};

function CurrencySelector({ value, onChange, disabled, error }) {
  const [isOpen, setIsOpen] = useState(false);
  const [search, setSearch] = useState('');
  const dropdownRef = useRef(null);

  const selectedCurrency = SUPPORTED_CURRENCIES.find((c) => c.code === value) || SUPPORTED_CURRENCIES[0];

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const filtered = SUPPORTED_CURRENCIES.filter(
    (c) =>
      c.code.toLowerCase().includes(search.toLowerCase()) ||
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.symbol.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="relative" ref={dropdownRef}>
      <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
        Currency <span className="text-rose-500">*</span>
      </label>
      <button
        type="button"
        disabled={disabled}
        onClick={() => {
          if (!disabled) {
            setIsOpen((prev) => !prev);
            setSearch('');
          }
        }}
        className={`w-full bg-white border rounded-lg px-3.5 py-2.5 text-sm text-slate-900 flex items-center justify-between focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition disabled:bg-slate-50 disabled:text-slate-500 text-left ${
          error ? 'border-rose-400 focus:border-rose-500' : 'border-slate-300 focus:border-blue-600'
        }`}
      >
        <span className="flex items-center gap-2 truncate">
          <span className="inline-flex items-center justify-center w-6 h-6 rounded bg-slate-100 text-slate-700 text-xs font-semibold font-mono">
            {selectedCurrency.symbol.trim() || selectedCurrency.code}
          </span>
          <span className="font-semibold text-slate-900">{selectedCurrency.code}</span>
          <span className="text-slate-500 text-xs truncate">— {selectedCurrency.name}</span>
        </span>
        <ChevronDown className={`h-4 w-4 text-slate-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      {isOpen && (
        <div className="absolute z-30 mt-1 w-full bg-white border border-slate-200 rounded-lg shadow-lg overflow-hidden max-h-64 flex flex-col">
          <div className="p-2 border-b border-slate-100 bg-slate-50 sticky top-0 flex items-center gap-2">
            <Search className="h-3.5 w-3.5 text-slate-400 shrink-0" />
            <input
              type="text"
              autoFocus
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search currency code or name..."
              className="w-full bg-transparent text-xs text-slate-900 focus:outline-none placeholder-slate-400"
            />
          </div>
          <div className="overflow-y-auto max-h-52 divide-y divide-slate-50">
            {filtered.length === 0 ? (
              <div className="px-3 py-3 text-xs text-slate-500 text-center">
                No matching currencies found.
              </div>
            ) : (
              filtered.map((c) => {
                const isSelected = c.code === value;
                return (
                  <button
                    key={c.code}
                    type="button"
                    onClick={() => {
                      onChange(c.code);
                      setIsOpen(false);
                      setSearch('');
                    }}
                    className={`w-full px-3 py-2 text-left text-xs flex items-center justify-between hover:bg-blue-50 transition cursor-pointer ${
                      isSelected ? 'bg-blue-50/70 font-semibold text-blue-900' : 'text-slate-800'
                    }`}
                  >
                    <div className="flex items-center gap-2 truncate">
                      <span className="inline-flex items-center justify-center w-5 h-5 rounded bg-slate-100 text-slate-700 font-mono text-[11px]">
                        {c.symbol.trim() || c.code}
                      </span>
                      <span className="font-semibold text-slate-900">{c.code}</span>
                      <span className="text-slate-500 truncate">{c.name}</span>
                    </div>
                    {isSelected && <Check className="h-3.5 w-3.5 text-blue-600 shrink-0" />}
                  </button>
                );
              })
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default function IdeaForm() {
  const navigate = useNavigate();
  const { setCurrentAnalysis, setCurrentIdea, setLoading: setGlobalLoading } = useAnalysis();

  const [formData, setFormData] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [apiError, setApiError] = useState(null);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
    if (errors[name]) setErrors((prev) => ({ ...prev, [name]: '' }));
    if (apiError) setApiError(null);
  };

  const validate = () => {
    const newErrors = {};
    if (!formData.title.trim()) newErrors.title = 'Business Idea Title is required.';
    if (!formData.description.trim()) {
      newErrors.description = 'Detailed Description is required.';
    } else if (formData.description.trim().length < 20) {
      newErrors.description = `Description must be at least 20 characters (currently ${formData.description.trim().length}).`;
    }
    if (!formData.industry.trim()) newErrors.industry = 'Please select an Industry / Category.';
    if (!formData.target_audience.trim()) newErrors.target_audience = 'Target Audience is required.';
    if (!formData.target_market.trim()) newErrors.target_market = 'Target Location / Market is required.';
    if (!formData.business_type.trim()) newErrors.business_type = 'Please select a Business Type.';
    if (!formData.currency || !formData.currency.trim()) {
      newErrors.currency = 'Currency selection is required.';
    } else if (!SUPPORTED_CURRENCIES.some((c) => c.code === formData.currency.toUpperCase())) {
      newErrors.currency = 'Please select a supported ISO 4217 currency.';
    }
    if (!formData.estimated_budget) {
      newErrors.estimated_budget = 'Estimated Budget is required.';
    } else {
      const budgetNum = parseFloat(formData.estimated_budget);
      if (isNaN(budgetNum) || budgetNum <= 0) {
        newErrors.estimated_budget = 'Estimated budget must be a positive number greater than 0.';
      }
    }
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (isSubmitting) return;
    if (!validate()) return;

    setIsSubmitting(true);
    setApiError(null);
    setGlobalLoading(true);

    try {
      const result = await analyzeBusinessIdea(formData);
      setCurrentAnalysis(result);
      setCurrentIdea(formData);
      navigate('/analysis');
    } catch (err) {
      console.error('Business idea analysis failed:', err);
      setApiError(err.message || 'An error occurred while evaluating your idea. Please try again.');
    } finally {
      setIsSubmitting(false);
      setGlobalLoading(false);
    }
  };

  const handleFillSample = () => {
    setFormData({
      title: 'Healthy Meal Subscription for College Students',
      description: 'A subscription service providing affordable healthy meals to college students who struggle to find nutritious and affordable food near their campus.',
      industry: 'Food and Subscription Services',
      target_audience: 'College students',
      target_market: 'Mumbai',
      business_type: 'Subscription',
      currency: 'INR',
      estimated_budget: '500000'
    });
    setErrors({});
    setApiError(null);
  };

  const inputClass = (hasError) =>
    `w-full bg-white border rounded-lg px-3.5 py-2.5 text-sm text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/20 transition disabled:bg-slate-50 disabled:text-slate-500 ${
      hasError ? 'border-rose-400 focus:border-rose-500' : 'border-slate-300 focus:border-blue-600'
    }`;

  const renderError = (field) =>
    errors[field] ? (
      <p className="text-xs text-rose-600 mt-1 flex items-center gap-1">
        <AlertCircle className="h-3.5 w-3.5 shrink-0" /> {errors[field]}
      </p>
    ) : null;

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 sm:p-8 shadow-sm">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 pb-5 mb-6">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="p-1 rounded-md bg-blue-50 text-blue-600">
              <Lightbulb className="h-4 w-4" />
            </span>
            <span className="text-xs font-semibold uppercase tracking-wider text-blue-700">
              Proposal Input
            </span>
          </div>
          <h2 className="text-xl font-bold text-slate-900 tracking-tight">
            Submit Business Idea For Evaluation
          </h2>
        </div>

        <button
          type="button"
          onClick={handleFillSample}
          disabled={isSubmitting}
          className="text-xs text-blue-700 hover:text-blue-800 bg-blue-50 hover:bg-blue-100 disabled:opacity-50 px-3.5 py-2 rounded-lg border border-blue-200 transition font-medium cursor-pointer self-start sm:self-auto"
        >
          Fill Sample Idea
        </button>
      </div>

      {apiError && (
        <div className="mb-6 p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-start gap-3">
          <AlertTriangle className="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
          <div className="flex-1">
            <span className="font-semibold block mb-0.5">Evaluation Error</span>
            <p className="leading-relaxed">{apiError}</p>
          </div>
          <button
            type="button"
            onClick={() => setApiError(null)}
            className="text-rose-700 hover:text-rose-900 font-semibold underline text-xs"
          >
            Dismiss
          </button>
        </div>
      )}

      {isSubmitting && (
        <div className="mb-6 p-4 rounded-lg bg-blue-50 border border-blue-200 text-blue-800 text-xs flex items-center gap-3">
          <Loader2 className="h-5 w-5 text-blue-600 animate-spin shrink-0" />
          <div>
            <span className="font-semibold block">Analyzing your business idea...</span>
            <span className="text-slate-600">
              Generating feasibility scores, SWOT matrix, competitors, and risk assessment.
            </span>
          </div>
        </div>
      )}

      <form onSubmit={handleSubmit} noValidate className="space-y-5">
        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
            Business Idea Title <span className="text-rose-500">*</span>
          </label>
          <input
            type="text"
            name="title"
            disabled={isSubmitting}
            value={formData.title}
            onChange={handleChange}
            placeholder="e.g., Healthy Meal Subscription for College Students"
            className={inputClass(errors.title)}
          />
          {renderError('title')}
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
            Detailed Description <span className="text-rose-500">*</span>
          </label>
          <textarea
            name="description"
            rows={4}
            disabled={isSubmitting}
            value={formData.description}
            onChange={handleChange}
            placeholder="Describe the core problem, your proposed solution, product/service offering, and how it delivers value to customers..."
            className={`${inputClass(errors.description)} resize-none`}
          />
          {renderError('description')}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
              Industry / Category <span className="text-rose-500">*</span>
            </label>
            <select
              name="industry"
              disabled={isSubmitting}
              value={formData.industry}
              onChange={handleChange}
              className={inputClass(errors.industry)}
            >
              <option value="" disabled>Select an Industry</option>
              {INDUSTRIES.map((ind, i) => (
                <option key={i} value={ind}>{ind}</option>
              ))}
            </select>
            {renderError('industry')}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
              Business Model <span className="text-rose-500">*</span>
            </label>
            <select
              name="business_type"
              disabled={isSubmitting}
              value={formData.business_type}
              onChange={handleChange}
              className={inputClass(errors.business_type)}
            >
              <option value="" disabled>Select Business Model</option>
              {BUSINESS_TYPES.map((bt, i) => (
                <option key={i} value={bt}>{bt}</option>
              ))}
            </select>
            {renderError('business_type')}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
              Target Audience <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              name="target_audience"
              disabled={isSubmitting}
              value={formData.target_audience}
              onChange={handleChange}
              placeholder="e.g., College students, Freelancers, SMBs"
              className={inputClass(errors.target_audience)}
            />
            {renderError('target_audience')}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
              Target Location / Market <span className="text-rose-500">*</span>
            </label>
            <input
              type="text"
              name="target_market"
              disabled={isSubmitting}
              value={formData.target_market}
              onChange={handleChange}
              placeholder="e.g., Mumbai, Tier-1 Cities, Global"
              className={inputClass(errors.target_market)}
            />
            {renderError('target_market')}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <CurrencySelector
              value={formData.currency}
              onChange={(code) => {
                setFormData((prev) => ({ ...prev, currency: code }));
                if (errors.currency) setErrors((prev) => ({ ...prev, currency: '' }));
                if (apiError) setApiError(null);
              }}
              disabled={isSubmitting}
              error={errors.currency}
            />
            {renderError('currency')}
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5 uppercase tracking-wider">
              Estimated Initial Budget ({getCurrencySymbol(formData.currency)} / {formData.currency}) <span className="text-rose-500">*</span>
            </label>
            <input
              type="number"
              name="estimated_budget"
              disabled={isSubmitting}
              min="1"
              step="any"
              value={formData.estimated_budget}
              onChange={handleChange}
              placeholder={`e.g., ${formData.currency === 'INR' ? '500000' : '50000'}`}
              className={inputClass(errors.estimated_budget)}
            />
            {renderError('estimated_budget')}
          </div>
        </div>

        <div className="pt-2">
          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full py-3.5 px-6 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm shadow-sm transition flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="h-4 w-4 text-white animate-spin" />
                <span>Analyzing your business idea...</span>
              </>
            ) : (
              <>
                <span>Validate Your Business Idea</span>
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
