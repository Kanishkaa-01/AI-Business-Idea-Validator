import React, { useRef } from "react";
import IdeaForm from "../components/IdeaForm";
import { ShieldCheck, TrendingUp, Target, BarChart2, ArrowDown } from "lucide-react";

const features = [
  {
    title: "Multidimensional Scoring",
    desc: "Quantitative 0-100 viability metrics across market demand, innovation, unit economics, and operational risk.",
    icon: BarChart2,
    color: "text-blue-600 bg-blue-50",
  },
  {
    title: "Automated SWOT Matrix",
    desc: "Objective evaluation of internal startup capabilities paired with external macro opportunities and threats.",
    icon: ShieldCheck,
    color: "text-emerald-600 bg-emerald-50",
  },
  {
    title: "Competitor Landscape",
    desc: "Identification of direct and indirect competitors with analysis of exploitable market vulnerabilities.",
    icon: Target,
    color: "text-indigo-600 bg-indigo-50",
  },
  {
    title: "Risk Mitigation",
    desc: "Actionable founder playbooks to anticipate cash burn, operational bottlenecks, and regulatory hurdles.",
    icon: TrendingUp,
    color: "text-amber-600 bg-amber-50",
  },
];

export default function Home() {
  const formRef = useRef(null);

  const scrollToForm = () => {
    formRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div className="space-y-12 pb-12">
      {/* Introduction Hero */}
      <section className="pt-10 pb-4 text-center max-w-3xl mx-auto px-4">
        <h1 className="text-3xl sm:text-4xl font-extrabold text-slate-900 tracking-tight leading-tight mb-4">
          AI-Powered Business Idea Validator
        </h1>
        <p className="text-base text-slate-600 max-w-2xl mx-auto leading-relaxed mb-6">
          Evaluate your startup concept with structured feasibility analysis,
          competitor intelligence, SWOT matrices, and quantitative viability
          scores.
        </p>
        <button
          onClick={scrollToForm}
          className="inline-flex items-center gap-2 px-6 py-3 rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm shadow-sm transition"
        >
          <span>Validate Your Business Idea</span>
          <ArrowDown className="h-4 w-4" />
        </button>
      </section>

      {/* Key Capabilities */}
      <section className="max-w-6xl mx-auto px-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {features.map((feat, idx) => {
            const Icon = feat.icon;
            return (
              <div
                key={idx}
                className="p-5 rounded-xl bg-white border border-slate-200 shadow-sm flex flex-col justify-between"
              >
                <div>
                  <div
                    className={`h-10 w-10 rounded-lg ${feat.color} flex items-center justify-center mb-3.5`}
                  >
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-sm font-bold text-slate-900 mb-1.5">
                    {feat.title}
                  </h3>
                  <p className="text-xs text-slate-600 leading-relaxed">
                    {feat.desc}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Embedded Submission Form */}
      <section ref={formRef} className="max-w-4xl mx-auto px-4 pt-2">
        <IdeaForm />
      </section>
    </div>
  );
}
