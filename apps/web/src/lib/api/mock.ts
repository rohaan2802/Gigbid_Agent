/**
 * Minimal local fixtures so the UI builds and demos without a live FastAPI backend.
 * Shapes mirror the typed client in ./client.ts.
 */

import type {
  AgentRun,
  AnalyticsSummary,
  HealthStatus,
  InboxJob,
  JobDetail,
  MemoryItem,
  MessageThread,
  PipelineCard,
  ProposalDraft,
  SettingsState,
  UserProfile,
} from '../../types'

export const mockUser: UserProfile = {
  id: 'user-reviewer',
  email: 'reviewer@gigbid.local',
  display_name: 'Alex Morgan',
  persona_id: 'ai_ml',
  hourly_rate_usd: 35,
  minimum_project_budget_usd: 200,
  weekly_connects_budget: 60,
  marketplace: 'gigsim',
  onboarded: true,
}

const evidenceChurn = {
  evidence_id: 'evidence-001',
  title: 'Customer churn classification coursework',
  summary:
    'Built a reproducible classification experiment using Python and scikit-learn. Compared logistic regression and random forest; documented precision and recall.',
  skills: ['Python', 'scikit-learn', 'classification', 'model evaluation'],
  outcome: 'coursework demonstration',
  source: 'synthetic sample',
}

const evidenceDashboard = {
  evidence_id: 'evidence-002',
  title: 'Analytics dashboard case study',
  summary: 'Shipped a Plotly/Dash prototype with filterable charts and documented data caveats.',
  skills: ['Python', 'dashboarding', 'Plotly'],
  outcome: 'prototype delivered',
  source: 'synthetic sample',
}

export const mockInbox: InboxJob[] = [
  {
    job_id: 'sample-job-001',
    title: 'Build a customer churn prediction baseline',
    description:
      'Create a reproducible Python baseline using tabular customer data. Compare logistic regression and random forest, report precision/recall, and document limitations.',
    fit_score: 0.86,
    risk: {
      score: 0.18,
      level: 'low',
      flags: [],
      explanation: 'Verified payment history; scope matches junior ML work.',
    },
    recommended_action: 'bid',
    price: {
      amount_usd: 380,
      currency: 'USD',
      rationale: 'Mid-range of client budget; aligns with floor rate and similar GigSim wins.',
      connects_cost: 8,
      connects_worth_it: true,
    },
    connects_cost: 8,
    created_at: '2026-11-14T09:12:00Z',
    client_name: 'Northwind Analytics',
  },
  {
    job_id: 'sample-job-002',
    title: 'Unpaid trial: complete a production dashboard',
    description:
      'Build a complete working analytics dashboard for free as a test. Contact the client on an external messaging app to receive credentials.',
    fit_score: 0.42,
    risk: {
      score: 0.94,
      level: 'critical',
      flags: ['unpaid_work', 'off_platform_contact'],
      explanation: 'Requests unpaid work and off-platform credentials — skip.',
    },
    recommended_action: 'skip',
    price: {
      amount_usd: 0,
      currency: 'USD',
      rationale: 'Budget is zero; Connects spend is not justified.',
      connects_cost: 10,
      connects_worth_it: false,
    },
    connects_cost: 10,
    created_at: '2026-11-14T11:40:00Z',
    client_name: 'QuickDash LLC',
  },
  {
    job_id: 'sample-job-003',
    title: 'Fine-tune a small classifier for ticket triage',
    description:
      'Need a lightweight text classifier for support tickets. Prefer sklearn or a small open model, clear evaluation plan, and handover docs.',
    fit_score: 0.74,
    risk: {
      score: 0.35,
      level: 'medium',
      flags: ['vague_timeline'],
      explanation: 'Client history is thin; timeline not specified clearly.',
    },
    recommended_action: 'review',
    price: {
      amount_usd: 520,
      currency: 'USD',
      rationale: 'Above midpoint due to documentation and evaluation deliverables.',
      connects_cost: 12,
      connects_worth_it: true,
    },
    connects_cost: 12,
    created_at: '2026-11-15T07:05:00Z',
    client_name: 'Helix Support Co.',
  },
]

export function mockJobDetail(jobId: string): JobDetail {
  const base = mockInbox.find((j) => j.job_id === jobId) ?? mockInbox[0]
  const isScam = base.job_id === 'sample-job-002'
  return {
    ...base,
    job_spec: {
      job_id: base.job_id,
      title: base.title,
      deliverables: isScam
        ? ['Full production dashboard', 'Off-platform handoff']
        : [
            'Reproducible training notebook',
            'Precision/recall report',
            'Limitations write-up',
          ],
      required_skills: isScam
        ? ['Python', 'dashboarding']
        : ['Python', 'scikit-learn', 'classification', 'model evaluation'],
      budget_min: base.price.amount_usd > 0 ? base.price.amount_usd * 0.7 : 0,
      budget_max: base.price.amount_usd > 0 ? base.price.amount_usd * 1.2 : 0,
      timeline_days: isScam ? 2 : 14,
      screening_questions: isScam
        ? []
        : ['How would you evaluate an imbalanced classifier?'],
      hidden_needs: isScam ? ['unpaid trial'] : ['clear documentation'],
    },
    fit: {
      score: base.fit_score,
      matched_skills: isScam ? ['Python'] : ['Python', 'scikit-learn', 'classification'],
      missing_skills: isScam ? ['dashboarding'] : ['deployment'],
      evidence_ids: isScam ? [evidenceDashboard.evidence_id] : [evidenceChurn.evidence_id],
      matrix: isScam
        ? [
            {
              requirement: 'Python',
              evidence: [evidenceDashboard],
              covered: true,
            },
            {
              requirement: 'dashboarding',
              evidence: [evidenceDashboard],
              covered: true,
            },
          ]
        : [
            {
              requirement: 'Python + scikit-learn baseline',
              evidence: [evidenceChurn],
              covered: true,
            },
            {
              requirement: 'model evaluation (precision/recall)',
              evidence: [evidenceChurn],
              covered: true,
            },
            {
              requirement: 'production deployment',
              evidence: [],
              covered: false,
            },
          ],
    },
    bid_reasoning: isScam
      ? 'Skip: unpaid work and off-platform contact violate policy and risk Connects waste.'
      : 'Strong skill overlap with verified portfolio evidence; Connects cost is justified by fit and budget band.',
    run_id: `run-${base.job_id}`,
    proposal_id: isScam ? null : `prop-${base.job_id}`,
  }
}

export const mockProposal: ProposalDraft = {
  proposal_id: 'prop-sample-job-001',
  job_id: 'sample-job-001',
  cover_letter:
    'Hi Northwind team — I can deliver a reproducible churn baseline in Python with scikit-learn. On a similar coursework project I compared logistic regression and random forest and reported precision/recall with clear limitations [[evidence-001]]. I would start with stratified splits, document class imbalance handling, and hand over a notebook plus a short evaluation memo.',
  screening_answers: [
    'For imbalanced classifiers I prefer precision/recall and PR-AUC over accuracy, use stratified CV, and report per-class metrics with a written caveat on threshold choice [[evidence-001]].',
  ],
  evidence_ids: ['evidence-001'],
  claims: [
    {
      claim: 'compared logistic regression and random forest and reported precision/recall',
      evidence_ids: ['evidence-001'],
      verified: true,
    },
    {
      claim: 'documented class imbalance handling',
      evidence_ids: ['evidence-001'],
      verified: true,
    },
  ],
  critic_comments: [
    {
      id: 'c1',
      severity: 'warn',
      target: 'opening',
      message: 'Opening is clear; consider naming the exact deliverables in sentence two.',
    },
  ],
  compliance_comments: [
    {
      id: 'g1',
      severity: 'info',
      rule: 'no_guarantees',
      message: 'No outcome guarantees detected.',
    },
  ],
  status: 'pending_review',
  run_id: 'run-sample-job-001',
  connects_cost: 8,
  dry_run: {
    would_send: {
      cover_letter:
        'Hi Northwind team — I can deliver a reproducible churn baseline in Python with scikit-learn...',
      screening_answers: [
        'For imbalanced classifiers I prefer precision/recall and PR-AUC over accuracy...',
      ],
      bid_amount_usd: 380,
    },
    connects_cost: 8,
    marketplace: 'gigsim',
    note: 'dry_run only — nothing is submitted until you approve.',
  },
}

export const mockPipeline: PipelineCard[] = [
  {
    id: 'pc-1',
    job_id: 'sample-job-001',
    title: 'Customer churn prediction baseline',
    client_name: 'Northwind Analytics',
    stage: 'drafted',
    fit_score: 0.86,
    amount_usd: 380,
    updated_at: '2026-11-15T08:00:00Z',
  },
  {
    id: 'pc-2',
    job_id: 'job-archived-01',
    title: 'NLP ticket tagging prototype',
    client_name: 'Helix Support Co.',
    stage: 'submitted',
    fit_score: 0.71,
    amount_usd: 450,
    updated_at: '2026-11-13T16:20:00Z',
  },
  {
    id: 'pc-3',
    job_id: 'job-archived-02',
    title: 'Pandas ETL cleanup',
    client_name: 'Riverbank Data',
    stage: 'viewed',
    fit_score: 0.68,
    amount_usd: 220,
    updated_at: '2026-11-12T12:00:00Z',
  },
  {
    id: 'pc-4',
    job_id: 'job-archived-03',
    title: 'Fraud feature engineering',
    client_name: 'Ledger Labs',
    stage: 'replied',
    fit_score: 0.79,
    amount_usd: 900,
    updated_at: '2026-11-11T09:30:00Z',
  },
  {
    id: 'pc-5',
    job_id: 'job-archived-04',
    title: 'Forecasting workshop notebook',
    client_name: 'Orbit Retail',
    stage: 'interview',
    fit_score: 0.81,
    amount_usd: 600,
    updated_at: '2026-11-10T14:00:00Z',
  },
  {
    id: 'pc-6',
    job_id: 'job-archived-05',
    title: 'Churn dashboard v1',
    client_name: 'Northwind Analytics',
    stage: 'hired',
    fit_score: 0.88,
    amount_usd: 1200,
    updated_at: '2026-11-01T10:00:00Z',
  },
  {
    id: 'pc-7',
    job_id: 'job-archived-06',
    title: 'Unpaid trial dashboard',
    client_name: 'QuickDash LLC',
    stage: 'lost',
    fit_score: 0.4,
    amount_usd: null,
    updated_at: '2026-11-09T18:00:00Z',
  },
]

export const mockThreads: MessageThread[] = [
  {
    thread_id: 'thread-1',
    job_id: 'job-archived-03',
    job_title: 'Fraud feature engineering',
    client_name: 'Ledger Labs',
    unread: 1,
    last_preview: 'Can you walk us through your evaluation plan?',
    updated_at: '2026-11-15T10:15:00Z',
    pending_approval: true,
    messages: [
      {
        id: 'm1',
        role: 'client',
        body: 'Thanks for the proposal. Can you walk us through your evaluation plan on a short call?',
        created_at: '2026-11-15T10:15:00Z',
      },
      {
        id: 'm0',
        role: 'freelancer',
        body: 'Happy to share a stratified CV plan and the metrics I would report.',
        created_at: '2026-11-14T18:00:00Z',
      },
    ],
    suggested_reply: {
      id: 'sr-1',
      body: 'Absolutely — I can cover the evaluation plan (stratified CV, PR-AUC, threshold notes) in a 20-minute call. Here are a few slots that work on my side.',
      interview_slots: [
        '2026-11-16T15:00:00Z',
        '2026-11-17T10:00:00Z',
        '2026-11-17T16:30:00Z',
      ],
    },
  },
  {
    thread_id: 'thread-2',
    job_id: 'job-archived-04',
    job_title: 'Forecasting workshop notebook',
    client_name: 'Orbit Retail',
    unread: 0,
    last_preview: 'Looking forward to Thursday.',
    updated_at: '2026-11-14T12:00:00Z',
    pending_approval: false,
    messages: [
      {
        id: 'm2',
        role: 'client',
        body: 'Looking forward to Thursday.',
        created_at: '2026-11-14T12:00:00Z',
      },
    ],
    suggested_reply: null,
  },
]

export function mockRun(runId: string): AgentRun {
  return {
    run_id: runId,
    job_id: 'sample-job-001',
    status: 'interrupted',
    started_at: '2026-11-15T08:00:00Z',
    pending_approval: true,
    trace_url: 'https://example.local/traces/run-sample-job-001',
    events: [
      {
        id: 'e1',
        ts: '2026-11-15T08:00:01Z',
        node: 'Scout',
        status: 'completed',
        message: 'Queued job sample-job-001',
      },
      {
        id: 'e2',
        ts: '2026-11-15T08:00:04Z',
        node: 'Job Analyst',
        status: 'completed',
        message: 'Extracted JobSpec (4 skills, 3 deliverables)',
      },
      {
        id: 'e3',
        ts: '2026-11-15T08:00:04Z',
        node: 'Risk Assessor',
        status: 'completed',
        message: 'Risk score 0.18 — low',
      },
      {
        id: 'e4',
        ts: '2026-11-15T08:00:05Z',
        node: 'Fit Matcher',
        status: 'completed',
        message: 'Fit 0.86 with evidence-001',
      },
      {
        id: 'e5',
        ts: '2026-11-15T08:00:08Z',
        node: 'Pricing Strategist',
        status: 'completed',
        message: 'Suggested $380 · 8 Connects',
      },
      {
        id: 'e6',
        ts: '2026-11-15T08:00:12Z',
        node: 'Proposal Writer',
        status: 'completed',
        message: 'Draft ready with 2 verified claims',
      },
      {
        id: 'e7',
        ts: '2026-11-15T08:00:14Z',
        node: 'Critic',
        status: 'completed',
        message: '1 soft suggestion; no grounding failures',
      },
      {
        id: 'e8',
        ts: '2026-11-15T08:00:15Z',
        node: 'Compliance Guard',
        status: 'completed',
        message: 'Policy pack OK',
      },
      {
        id: 'e9',
        ts: '2026-11-15T08:00:16Z',
        node: 'Approval Gate',
        status: 'interrupted',
        message: 'Waiting for human approval',
        detail: 'Resume via POST /api/approvals',
      },
    ],
  }
}

export const mockAnalytics: AnalyticsSummary = {
  reply_rate: 0.34,
  hire_rate: 0.12,
  connects_spent: 48,
  connects_budget: 60,
  by_category: [
    { category: 'ML / classification', reply_rate: 0.41, hire_rate: 0.18, count: 22 },
    { category: 'Dashboards', reply_rate: 0.22, hire_rate: 0.05, count: 14 },
    { category: 'Data cleaning', reply_rate: 0.28, hire_rate: 0.09, count: 19 },
  ],
  latency_p95_ms: 18400,
  cost_per_proposal_usd: 0.08,
  cost_per_job_usd: 0.03,
  top_rejection_reasons: [
    { reason: 'Weak grounding on deployment claims', count: 7 },
    { reason: 'Budget below floor', count: 5 },
    { reason: 'Risk flags (off-platform)', count: 4 },
  ],
}

export const mockSettings: SettingsState = {
  autonomy: 'draft',
  weekly_connects_budget: 60,
  hourly_rate_usd: 35,
  minimum_project_budget_usd: 200,
  llm_model: 'qwen/qwen3.8-flash',
  model_profile: 'open',
  llm_configured: false,
  available_models: [
    { id: 'qwen/qwen3.8-flash', label: 'Qwen3.8 Flash (open / fast)', profile: 'open' },
    { id: 'meta-llama/llama-3.1-8b-instruct', label: 'Llama 3.1 8B (open)', profile: 'open' },
    { id: 'google/gemini-2.5-flash', label: 'Gemini 2.5 Flash', profile: 'open' },
    { id: 'openai/gpt-4o-mini', label: 'GPT-4o mini (paid)', profile: 'paid' },
    { id: 'anthropic/claude-sonnet-5', label: 'Claude Sonnet 5 (paid)', profile: 'paid' },
  ],
  saved_searches: [
    { id: 'ss-1', query: 'python langchain rag', schedule: 'every 3h' },
    { id: 'ss-2', query: 'scikit-learn churn prediction', schedule: 'daily' },
    { id: 'ss-3', query: 'NLP ticket classifier', schedule: 'every 6h' },
  ],
  connected_accounts: [
    { provider: 'gigsim', status: 'connected' },
    { provider: 'upwork', status: 'not_connected' },
  ],
  marketplace_mode: 'gigsim',
  portfolio_mcp: {
    package: 'gigbid-portfolio-mcp',
    repo: 'https://github.com/rohaan2802/Gigbid_Agent',
    local: 'python -m mcp_servers.portfolio.server',
    uvx: 'uvx --from git+https://github.com/rohaan2802/Gigbid_Agent.git gigbid-portfolio-mcp',
    tools: ['search_evidence', 'get_case_study', 'list_skills', 'github_to_case_studies'],
  },
}

export const mockMemory: MemoryItem[] = [
  {
    id: 'mem-1',
    kind: 'style',
    content: 'Prefer short openings; avoid “I am passionate about…”',
    created_at: '2026-11-10T09:00:00Z',
    source: 'user_edit',
  },
  {
    id: 'mem-2',
    kind: 'preference',
    content: 'Skip unpaid trials automatically when autonomy ≥ draft',
    created_at: '2026-11-11T12:00:00Z',
    source: 'promotion_rule',
  },
  {
    id: 'mem-3',
    kind: 'outcome',
    content: 'Northwind hired after precision/recall-focused proposal',
    created_at: '2026-11-02T16:00:00Z',
    source: 'pipeline_outcome',
  },
]

export const mockHealthOk: HealthStatus = {
  api: 'ok',
  marketplace: 'ok',
}

export const mockHealthDegraded: HealthStatus = {
  api: 'ok',
  marketplace: 'unavailable',
  message: 'Marketplace unavailable — GigSim/Upwork adapter is unreachable. Read-only mock data shown.',
}
