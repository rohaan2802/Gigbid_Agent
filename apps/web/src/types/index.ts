/** Shared domain types aligned with FastAPI / agent handoffs. */

export type PersonaId = 'ai_ml' | 'fullstack' | 'data_analyst' | 'custom'

export type MarketplaceMode = 'gigsim' | 'upwork'

export type RiskLevel = 'low' | 'medium' | 'high' | 'critical'

export type BidDecision = 'bid' | 'skip' | 'review'

export type PipelineStage =
  | 'drafted'
  | 'submitted'
  | 'viewed'
  | 'replied'
  | 'interview'
  | 'hired'
  | 'lost'

export type ApprovalAction = 'approve' | 'edit' | 'reject'

export type AutonomyLevel = 'suggest' | 'draft' | 'auto_skip_low_fit'

export interface UserProfile {
  id: string
  email: string
  display_name: string
  persona_id: PersonaId
  hourly_rate_usd: number
  minimum_project_budget_usd: number
  weekly_connects_budget: number
  marketplace: MarketplaceMode
  onboarded: boolean
}

export interface OnboardingPayload {
  email: string
  password: string
  persona_id: PersonaId
  hourly_rate_usd: number
  minimum_project_budget_usd: number
  weekly_connects_budget: number
  marketplace: MarketplaceMode
}

export interface JobSpec {
  job_id: string
  title: string
  deliverables: string[]
  required_skills: string[]
  budget_min: number | null
  budget_max: number | null
  timeline_days: number | null
  screening_questions: string[]
  hidden_needs: string[]
}

export interface RiskReport {
  score: number
  level: RiskLevel
  flags: string[]
  explanation: string
}

export interface EvidenceItem {
  evidence_id: string
  title: string
  summary: string
  skills: string[]
  outcome?: string
  source?: string
}

export interface RequirementEvidence {
  requirement: string
  evidence: EvidenceItem[]
  covered: boolean
}

export interface FitReport {
  score: number
  matched_skills: string[]
  missing_skills: string[]
  evidence_ids: string[]
  matrix: RequirementEvidence[]
}

export interface PriceQuote {
  amount_usd: number
  currency: string
  rationale: string
  connects_cost: number
  connects_worth_it: boolean
}

export interface InboxJob {
  job_id: string
  title: string
  description: string
  fit_score: number
  risk: RiskReport
  recommended_action: BidDecision
  price: PriceQuote
  connects_cost: number
  created_at: string
  client_name: string
}

export interface JobDetail extends InboxJob {
  job_spec: JobSpec
  fit: FitReport
  bid_reasoning: string
  run_id: string | null
  proposal_id: string | null
}

export interface ClaimEvidence {
  claim: string
  evidence_ids: string[]
  verified: boolean
}

export interface CriticComment {
  id: string
  severity: 'info' | 'warn' | 'error'
  target: string
  message: string
}

export interface ComplianceComment {
  id: string
  rule: string
  severity: 'info' | 'warn' | 'error'
  message: string
}

export interface ProposalDraft {
  proposal_id: string
  job_id: string
  cover_letter: string
  screening_answers: string[]
  evidence_ids: string[]
  claims: ClaimEvidence[]
  critic_comments: CriticComment[]
  compliance_comments: ComplianceComment[]
  status: 'pending_review' | 'approved' | 'rejected' | 'edited'
  run_id: string
  connects_cost: number
  dry_run?: DryRunPreview
}

export interface DryRunPreview {
  would_send: {
    cover_letter: string
    screening_answers: string[]
    bid_amount_usd: number
  }
  connects_cost: number
  marketplace: MarketplaceMode
  note: string
}

export interface ApprovalRequest {
  thread_id: string
  action: ApprovalAction
  edited_draft?: string
  edited_answers?: string[]
  reason?: string
  dry_run?: boolean
}

export interface ApprovalResponse {
  ok: boolean
  status: string
  message: string
  thread?: MessageThread
  sent?: Message
}

export interface PipelineCard {
  id: string
  job_id: string
  title: string
  client_name: string
  stage: PipelineStage
  fit_score: number
  amount_usd: number | null
  updated_at: string
  /** Demo / UI extras */
  connects_cost?: number
  risk_level?: string
  skills?: string[]
  days_in_stage?: number
  proposal_status?: string
  cover_preview?: string
  marketplace?: string
}

export interface SuggestedReply {
  id: string
  body: string
  interview_slots: string[]
}

export interface Message {
  id: string
  role: 'client' | 'freelancer' | 'system'
  body: string
  created_at: string
}

export interface MessageThread {
  thread_id: string
  job_id: string
  job_title: string
  client_name: string
  unread: number
  last_preview: string
  updated_at: string
  messages: Message[]
  suggested_reply: SuggestedReply | null
  pending_approval: boolean
}

export interface RunEvent {
  id: string
  ts: string
  node: string
  status: 'started' | 'completed' | 'error' | 'interrupted'
  message: string
  detail?: string
}

export interface AgentRun {
  run_id: string
  job_id: string
  status: 'running' | 'interrupted' | 'completed' | 'failed'
  started_at: string
  events: RunEvent[]
  trace_url: string | null
  pending_approval: boolean
}

export interface AnalyticsSummary {
  reply_rate: number
  hire_rate: number
  connects_spent: number
  connects_budget: number
  by_category: { category: string; reply_rate: number; hire_rate: number; count: number }[]
  latency_p95_ms: number
  cost_per_proposal_usd: number
  cost_per_job_usd: number
  top_rejection_reasons: { reason: string; count: number }[]
}

export interface MemoryItem {
  id: string
  kind: 'style' | 'preference' | 'outcome'
  content: string
  created_at: string
  source: string
}

export interface ModelOption {
  id: string
  label: string
  profile: 'open' | 'paid' | string
}

export interface SettingsState {
  autonomy: AutonomyLevel
  weekly_connects_budget: number
  hourly_rate_usd: number
  minimum_project_budget_usd: number
  llm_model: string
  model_profile: 'open' | 'paid' | string
  available_models: ModelOption[]
  llm_configured?: boolean
  llm_last_provider?: string | null
  saved_searches: { id: string; query: string; schedule: string }[]
  connected_accounts: { provider: MarketplaceMode | string; status: string }[]
  marketplace_mode?: string
  skipped_job_count?: number
  portfolio_mcp?: {
    package: string
    repo: string
    local: string
    uvx: string
    tools: string[]
  }
}

export interface HealthStatus {
  api: 'ok' | 'down'
  marketplace: 'ok' | 'degraded' | 'unavailable'
  message?: string
}
