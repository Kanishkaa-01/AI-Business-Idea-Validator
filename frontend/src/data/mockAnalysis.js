export const mockBusinessAnalysis = {
  business_analysis: {
    summary: "A specialized meal subscription service delivering freshly prepared, nutritionist-balanced, budget-friendly meal boxes directly to university students and young hostellers around metropolitan campuses.",
    problem: "University students frequently face lack of time, high local junk food costs, poor hygiene in street canteens, and zero affordable options for healthy daily meals.",
    proposed_solution: "A digital subscription meal plan offering flexible lunch and dinner boxes with verified nutritional macros, local ingredient sourcing, and campus delivery hubs.",
    unique_value_proposition: "Nutritious chef-prepared meals priced under average cafeteria fast food, scheduled around university lecture timings with flexible skip/pause features.",
    target_customers: "Undergraduate and graduate students living in campus hostels, PGs, and shared rental apartments in tier-1/tier-2 education hubs.",
    business_feasibility: "Highly operationally feasible using a cloud-kitchen hub-and-spoke model, bulk raw grocery procurement, and batched campus drop-offs.",
    market_potential: "Rapidly growing Indian student consumer market with over 40 million higher education students spending significantly on unorganized food.",
    business_opportunities: "Expansion into campus tuck-shop partnerships, university sports team nutritional plans, and corporate fresher onboarding meals."
  },
  competitors: [
    {
      name: "Local Tiffin Services / Dabbawalas",
      description: "Traditional unorganized home-cooked food providers operating on cash or monthly informal billing.",
      strengths: ["Low cost", "Established presence", "Familiar regional taste"],
      weaknesses: ["No hygiene transparency", "Inconsistent menu", "No mobile app tracking or payment flexibility"]
    },
    {
      name: "Food Delivery Apps (Swiggy / Zomato)",
      description: "On-demand food aggregator platforms providing instant delivery from commercial restaurants.",
      strengths: ["Massive restaurant variety", "Fast delivery network", "High brand penetration"],
      weaknesses: ["High delivery fees and platform markups", "Not economically viable for daily student meals", "Lack of macro-nutrition focus"]
    },
    {
      name: "Campus Hostels & Messes",
      description: "On-campus dining halls with fixed, mandatory semester meal fees.",
      strengths: ["Zero commute", "Extremely cheap or bundled with hostel", "Guaranteed availability"],
      weaknesses: ["Notoriously poor taste and repetitive menu", "Strict dining windows", "High student dissatisfaction"]
    }
  ],
  swot: {
    strengths: [
      "Targeted niche solving a genuine, daily recurring student necessity.",
      "Predictable recurring revenue model with advance weekly/monthly subscriptions.",
      "Cost efficiencies achieved via aggregated bulk delivery to designated campus points.",
      "High organic word-of-mouth student referral potential."
    ],
    weaknesses: [
      "Thin profit margins per meal box requiring high volume density.",
      "Campus seasonality: significant demand drops during semester breaks and vacations.",
      "Operational sensitivity to daily supply chain fluctuations and food shelf-life."
    ],
    opportunities: [
      "Student campus ambassador marketing to drive viral peer adoption.",
      "Micro-nutrition customization (e.g. high-protein gym plans, vegan/keto options).",
      "Partnership with university administration for official catering endorsements."
    ],
    threats: [
      "Inflation in staple food ingredients (vegetables, grains, cooking oil).",
      "Aggressive discounts from venture-backed quick-commerce food brands.",
      "Campus security regulations restricting third-party delivery access."
    ]
  },
  risks: [
    {
      category: "Operational",
      risk: "Delivery delays during peak lecture lunch windows (1:00 PM - 2:00 PM)",
      severity: "High",
      mitigation: "Pre-stage warm delivery vans at designated campus gates 20 minutes prior to lunch bell."
    },
    {
      category: "Financial",
      risk: "Revenue seasonality and idle kitchen overhead during summer/winter campus recesses",
      severity: "Medium",
      mitigation: "Pivot delivery capacity during vacation months to local corporate tech parks and co-working spaces."
    },
    {
      category: "Market",
      risk: "High customer churn as students graduate or switch accommodation",
      severity: "Medium",
      mitigation: "Implement freshers' welcome discounts and referral reward credits for senior mentors."
    },
    {
      category: "Health & Safety",
      risk: "Food safety or hygiene concerns risking brand reputation",
      severity: "Critical",
      mitigation: "FSSAI certified commercial kitchens, tamper-evident seals, and daily digital kitchen hygiene logs."
    }
  ],
  currency: "INR",
  viability_scores: {
    market_potential: 88.0,
    innovation: 70.0,
    competitive_advantage: 65.0,
    competition: 65.0,
    financial_feasibility: 76.0,
    growth_potential: 82.0,
    risk_level: 55.0,
    overall_score: 71.0
  },
  verdict: "Moderate Potential",
  recommendations: [
    "Launch an initial 2-week pilot with 50 students across two dense campus hostels to test menu preferences.",
    "Formulate 3 simplified core meal tiers (Standard Veg, High-Protein Non-Veg, Economy Budget).",
    "Partner with 5 energetic student micro-influencers on campus to initiate pre-orders.",
    "Invest in insulated multi-compartment delivery containers to guarantee food temperature.",
    "Establish reliable contingency supplier contracts for staple produce to hedge against price volatility."
  ],
  sources: [
    {
      title: "Indian Food Services and Cloud Kitchen Industry Report 2024",
      url: "https://example.com/reports/india-cloud-kitchen-2024",
      source_type: "industry_report",
      relevance_summary: "Projects 18% CAGR in organized student meal deliveries and cloud kitchen hub economics across metro campuses.",
      publication_date: "2024-03-15",
      evidence_status: "verified"
    },
    {
      title: "Campus Dining Trends & Student Spending Habits in Higher Education",
      url: "https://example.com/research/campus-dining-trends",
      source_type: "web_search",
      relevance_summary: "Analyzes average monthly discretionary food spend of hostel students (₹3,000 - ₹5,500/month).",
      publication_date: "2024-01-20",
      evidence_status: "verified"
    }
  ],
  agent_statuses: {
    market_research: {
      agent_name: "market_research",
      status: "completed",
      message: "Identified student demand signals and mapped university hostel hubs",
      duration_seconds: 1.42
    },
    competitor_analysis: {
      agent_name: "competitor_analysis",
      status: "completed",
      message: "Benchmarked 3 competitor profiles against local tiffins and delivery apps",
      duration_seconds: 1.18
    },
    financial_feasibility: {
      agent_name: "financial_feasibility",
      status: "completed",
      message: "Modeled meal unit economics, gross margins, and break-even runway",
      duration_seconds: 0.95
    },
    risk_assessment: {
      agent_name: "risk_assessment",
      status: "completed",
      message: "Evaluated 4 operational and health/safety risk vectors with mitigations",
      duration_seconds: 1.05
    },
    strategy_swot: {
      agent_name: "strategy_swot",
      status: "completed",
      message: "Synthesized SWOT matrix and 5-point phased launch roadmap",
      duration_seconds: 1.25
    },
    validation: {
      agent_name: "validation",
      status: "completed",
      message: "Reconciled currency to INR and audited internal consistency",
      duration_seconds: 0.82
    }
  },
  validation_summary: {
    status: "passed",
    contradictions_detected: [],
    unsupported_claims: [],
    missing_evidence_warnings: [],
    reconciliation_notes: [
      "Verified budget consistency with proposed ₹2,00,000 initial allocation.",
      "Audited unit economics against regional kitchen operating benchmarks."
    ],
    remaining_limitations: [
      "Delivery window congestion during lecture dismissals requires localized driver dispatch."
    ]
  },
  financial_details: {
    currency: "INR",
    initial_budget: 200000,
    budget_adequacy: "Sufficient for 2-month pilot phase covering kitchen deposit, packaging inventory, and initial delivery gear.",
    revenue_streams: [
      "Monthly prepaid student subscription plans (Lunch + Dinner)",
      "Flexible 10-meal pass tickets for hybrid campus commuters",
      "Special exam-week nutritious late-night snack add-ons"
    ],
    pricing_assumptions: [
      "₹85 per standard vegetarian box; ₹115 per high-protein non-veg box",
      "Average monthly subscription: ₹3,200 per student (30 days, lunch only)"
    ],
    startup_costs_estimate: 85000,
    recurring_monthly_costs_estimate: 60000,
    break_even_units_or_users: 120,
    break_even_timeframe_months: 4,
    gross_margin_estimate: 42.5,
    feasibility_assessment: "Operationally feasible with batched deliveries to central campus gates reducing per-meal transport overhead.",
    cost_control_measures: [
      "Bulk weekly procurement of staple grains and legumes directly from agricultural markets",
      "Batched campus drops during fixed 30-minute delivery intervals to minimize fuel burn"
    ],
    assumptions: [
      "Minimum 40 active subscribers per target campus cluster to maintain kitchen efficiency",
      "Kitchen space sub-leased during morning/afternoon off-peak hours from existing diner"
    ],
    financial_uncertainties: [
      "Seasonal student migration during 2-month summer break"
    ]
  }
};
