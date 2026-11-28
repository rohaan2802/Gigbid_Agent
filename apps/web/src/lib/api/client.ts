/**
 * Thin typed GigBid API client matching the intended FastAPI surface.
 *
 * OpenAPI codegen is intended for production (generate from FastAPI /openapi.json
 * into this folder and do not hand-edit generated files). This hand-written client
 * keeps the UI unblocked while the backend schema stabilizes.
 */

import type {
  AgentRun,
  AnalyticsSummary,
  ApprovalRequest,
  ApprovalResponse,
  HealthStatus,
  InboxJob,
  JobDetail,
  MemoryItem,
  MessageThread,
  OnboardingPayload,
  PipelineCard,
  ProposalDraft,
  RunEvent,
  SettingsState,
  UserProfile,
} from '../../types'
import {
  mockAnalytics,
  mockHealthDegraded,
  mockHealthOk,
  mockInbox,
  mockJobDetail,
  mockMemory,
  mockPipeline,
  mockProposal,
  mockRun,
  mockSettings,
  mockThreads,
  mockUser,
} from './mock'

/** Same-origin on Render (empty); local Vite defaults to API on :8000 */
function resolveApiBase(): string {
  const raw = import.meta.env.VITE_API_URL as string | undefined
  if (raw !== undefined && String(raw).trim() !== '') {
    return String(raw).replace(/\/$/, '')
  }
  if (import.meta.env.PROD) return ''
  return 'http://127.0.0.1:8000'
}
const API_BASE = resolveApiBase()
const FORCE_MOCKS = String(import.meta.env.VITE_USE_MOCKS ?? 'false').toLowerCase() === 'true'

type HttpMethod = 'GET' | 'POST' | 'PATCH' | 'DELETE'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
    this.name = 'ApiError'
  }
}

const TOKEN_KEY = 'gigbid_token'
const USER_CACHE_KEY = 'gigbid_user'

function readPersistedToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY) || sessionStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

/** Session token — restored from localStorage on boot when present. */
let authToken: string | null = readPersistedToken()
let useMocks = FORCE_MOCKS

/** Wipe disk-saved login (logout / invalid session). */
export function clearPersistedSession(): void {
  try {
    localStorage.removeItem(TOKEN_KEY)
    sessionStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_CACHE_KEY)
  } catch {
    /* private mode */
  }
}

/** Full logout: memory + disk. */
export function wipeSession(): void {
  authToken = null
  clearPersistedSession()
}

export function getApiBase(): string {
  return API_BASE
}

export function isMockMode(): boolean {
  return useMocks
}

export function setAuthToken(token: string | null) {
  authToken = token
  try {
    if (token) {
      localStorage.setItem(TOKEN_KEY, token)
      sessionStorage.setItem(TOKEN_KEY, token)
    } else {
      clearPersistedSession()
    }
  } catch {
    /* private mode */
  }
}

export function getAuthToken(): string | null {
  if (authToken) return authToken
  authToken = readPersistedToken()
  return authToken
}

async function request<T>(
  path: string,
  options: {
    method?: HttpMethod
    body?: unknown
    signal?: AbortSignal
    /** Auth must always hit the live API even if other calls fell into mock mode */
    forceLive?: boolean
  } = {},
): Promise<T> {
  if (useMocks && !options.forceLive) throw new ApiError(503, 'mock mode')

  const token = getAuthToken()
  const res = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? 'GET',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    signal: options.signal,
  })

  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new ApiError(res.status, text || res.statusText)
  }

  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

function authDetail(err: unknown, fallback: string): string {
  if (!(err instanceof ApiError)) return fallback
  try {
    const parsed = JSON.parse(err.message) as { detail?: string }
    if (parsed.detail) return parsed.detail
  } catch {
    /* raw body */
  }
  if (err.message && err.message !== 'mock mode') return err.message
  return fallback
}

async function withFallback<T>(live: () => Promise<T>, fallback: () => T | Promise<T>): Promise<T> {
  if (FORCE_MOCKS) {
    useMocks = true
    return fallback()
  }
  try {
    const value = await live()
    useMocks = false
    return value
  } catch {
    useMocks = true
    return fallback()
  }
}

function delay(ms: number) {
  return new Promise((r) => setTimeout(r, ms))
}

export const api = {
  async health(): Promise<HealthStatus> {
    return withFallback(
      () => request<HealthStatus>('/api/health'),
      () => (FORCE_MOCKS ? mockHealthDegraded : mockHealthOk),
    )
  },

  async login(email: string, password: string): Promise<{ token: string; user: UserProfile }> {
    // Auth must hit the real API — no silent mock (that faked "success" with no DB write)
    if (FORCE_MOCKS) {
      await delay(200)
      const user = { ...mockUser, email, onboarded: true }
      setAuthToken('mock-token')
      return { token: 'mock-token', user }
    }
    try {
      const data = await request<{ token: string; user: UserProfile }>('/api/auth/login', {
        method: 'POST',
        body: { email, password },
        forceLive: true,
      })
      useMocks = false
      setAuthToken(data.token)
      return data
    } catch (err) {
      throw new Error(
        authDetail(
          err,
          import.meta.env.PROD
            ? 'Cannot reach API. Refresh the page or check the Render service is live.'
            : 'API not running. Start with run.py so GigSim+API are up.',
        ),
      )
    }
  },

  async register(
    email: string,
    password: string,
    display_name?: string,
  ): Promise<{ token: string; user: UserProfile }> {
    if (FORCE_MOCKS) {
      await delay(200)
      const user = {
        ...mockUser,
        email,
        display_name: display_name || email.split('@')[0],
        onboarded: true,
      }
      setAuthToken('mock-token')
      return { token: 'mock-token', user }
    }
    try {
      const data = await request<{ token: string; user: UserProfile }>('/api/auth/register', {
        method: 'POST',
        body: { email, password, display_name, persona: 'ai_ml_engineer' },
        forceLive: true,
      })
      useMocks = false
      setAuthToken(data.token)
      return data
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        throw new Error('Account already exists — use Sign in.')
      }
      throw new Error(
        authDetail(
          err,
          import.meta.env.PROD
            ? 'Cannot reach API. Refresh the page or check the Render service is live.'
            : 'API not running. Start with run.py so accounts save to data/gigbid.db.',
        ),
      )
    }
  },

  async me(): Promise<UserProfile | null> {
    const token = getAuthToken()
    if (!token && !FORCE_MOCKS) return null
    if (FORCE_MOCKS) return mockUser
    try {
      return await request<UserProfile>('/api/auth/me', { forceLive: true })
    } catch (err) {
      // Only treat hard 401 as logged-out. Network blips on reload must not wipe session.
      if (err instanceof ApiError && err.status === 401) return null
      throw err
    }
  },

  async completeOnboarding(payload: OnboardingPayload): Promise<UserProfile> {
    return withFallback(
      () =>
        request<UserProfile>('/api/onboarding', {
          method: 'POST',
          body: payload,
        }),
      async () => {
        await delay(250)
        return {
          ...mockUser,
          email: payload.email,
          persona_id: payload.persona_id,
          hourly_rate_usd: payload.hourly_rate_usd,
          minimum_project_budget_usd: payload.minimum_project_budget_usd,
          weekly_connects_budget: payload.weekly_connects_budget,
          marketplace: payload.marketplace,
          onboarded: true,
        }
      },
    )
  },

  async listJobs(query?: string): Promise<InboxJob[]> {
    const q = (query || '').trim()
    const qs = new URLSearchParams({ ranked: 'true' })
    if (q) qs.set('q', q)
    return withFallback(
      () => request<InboxJob[]>(`/api/jobs?${qs.toString()}`),
      async () => {
        await delay(200)
        const all = [...mockInbox].sort((a, b) => b.fit_score - a.fit_score)
        if (!q) return all
        const needle = q.toLowerCase()
        return all.filter(
          (j) =>
            j.title.toLowerCase().includes(needle) ||
            j.description.toLowerCase().includes(needle),
        )
      },
    )
  },

  async markJobOutcome(jobId: string, outcome: 'won' | 'lost' = 'won'): Promise<void> {
    return withFallback(
      () =>
        request<void>(`/api/jobs/${encodeURIComponent(jobId)}/outcome`, {
          method: 'POST',
          body: { outcome },
        }),
      async () => {
        await delay(150)
      },
    )
  },

  async getJob(jobId: string): Promise<JobDetail> {
    return withFallback(
      () => request<JobDetail>(`/api/jobs/${encodeURIComponent(jobId)}`),
      async () => {
        await delay(200)
        return mockJobDetail(jobId)
      },
    )
  },

  async skipJob(jobId: string): Promise<void> {
    return withFallback(
      () =>
        request<void>(`/api/jobs/${encodeURIComponent(jobId)}/skip`, { method: 'POST' }),
      async () => {
        await delay(150)
      },
    )
  },

  async getProposal(jobId: string): Promise<ProposalDraft> {
    return withFallback(
      () => request<ProposalDraft>(`/api/proposals/by-job/${encodeURIComponent(jobId)}`),
      async () => {
        await delay(200)
        return { ...mockProposal, job_id: jobId, proposal_id: `prop-${jobId}` }
      },
    )
  },

  async updateProposal(
    proposalId: string,
    patch: { cover_letter?: string; screening_answers?: string[] },
  ): Promise<ProposalDraft> {
    return withFallback(
      () =>
        request<ProposalDraft>(`/api/proposals/${encodeURIComponent(proposalId)}`, {
          method: 'PATCH',
          body: patch,
        }),
      async () => {
        await delay(200)
        return {
          ...mockProposal,
          proposal_id: proposalId,
          ...patch,
          status: 'edited',
        }
      },
    )
  },

  async dryRunProposal(proposalId: string): Promise<ProposalDraft> {
    return withFallback(
      () =>
        request<ProposalDraft>(`/api/proposals/${encodeURIComponent(proposalId)}/dry-run`, {
          method: 'POST',
        }),
      async () => {
        await delay(200)
        return mockProposal
      },
    )
  },

  /** Resume an interrupted LangGraph thread after human approval. */
  async submitApproval(payload: ApprovalRequest): Promise<ApprovalResponse> {
    return withFallback(
      () =>
        request<ApprovalResponse>('/api/approvals', {
          method: 'POST',
          body: payload,
        }),
      async () => {
        await delay(300)
        return {
          ok: true,
          status: payload.action === 'reject' ? 'rejected' : 'resumed',
          message:
            payload.action === 'reject'
              ? `Rejected: ${payload.reason ?? 'no reason'}`
              : payload.dry_run
                ? 'Dry-run preview only — graph not resumed for send.'
                : `Approval (${payload.action}) accepted; graph resumed.`,
        }
      },
    )
  },

  async listPipeline(): Promise<PipelineCard[]> {
    return withFallback(
      () => request<PipelineCard[]>('/api/pipeline'),
      async () => {
        await delay(200)
        return mockPipeline
      },
    )
  },

  async listThreads(): Promise<MessageThread[]> {
    return withFallback(
      () => request<MessageThread[]>('/api/messages'),
      async () => {
        await delay(200)
        return mockThreads
      },
    )
  },

  async getThread(threadId: string): Promise<MessageThread> {
    return withFallback(
      () => request<MessageThread>(`/api/messages/${encodeURIComponent(threadId)}`),
      async () => {
        await delay(150)
        return mockThreads.find((t) => t.thread_id === threadId) ?? mockThreads[0]
      },
    )
  },

  async approveMessage(
    threadId: string,
    body: { reply: string; interview_slots?: string[] },
  ): Promise<ApprovalResponse> {
    return withFallback(
      () =>
        request<ApprovalResponse>(`/api/messages/${encodeURIComponent(threadId)}/approve`, {
          method: 'POST',
          body,
        }),
      async () => {
        await delay(250)
        return { ok: true, status: 'sent_draft', message: 'Reply approved and queued as marketplace draft.' }
      },
    )
  },

  async getRun(runId: string): Promise<AgentRun> {
    return withFallback(
      () => request<AgentRun>(`/api/runs/${encodeURIComponent(runId)}`),
      async () => {
        await delay(150)
        return mockRun(runId)
      },
    )
  },

  /**
   * Subscribe to SSE run progress from /api/runs/:id/stream.
   * Falls back to a mocked event replay when the API is unavailable.
   */
  streamRun(
    runId: string,
    handlers: {
      onEvent: (event: RunEvent) => void
      onDone?: () => void
      onError?: (err: Error) => void
    },
  ): () => void {
    if (FORCE_MOCKS || useMocks) {
      const run = mockRun(runId)
      let i = 0
      const timer = window.setInterval(() => {
        if (i >= run.events.length) {
          window.clearInterval(timer)
          handlers.onDone?.()
          return
        }
        handlers.onEvent(run.events[i])
        i += 1
      }, 400)
      return () => window.clearInterval(timer)
    }

    // EventSource cannot send Authorization — use fetch stream with bearer token.
    const url = `${API_BASE}/api/runs/${encodeURIComponent(runId)}/stream`
    const ac = new AbortController()
    ;(async () => {
      try {
        const res = await fetch(url, {
          headers: {
            Accept: 'text/event-stream',
            ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
          },
          signal: ac.signal,
        })
        if (!res.ok || !res.body) {
          throw new Error(`SSE HTTP ${res.status}`)
        }
        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const chunks = buffer.split('\n\n')
          buffer = chunks.pop() || ''
          for (const chunk of chunks) {
            const lines = chunk.split('\n')
            const eventLine = lines.find((l) => l.startsWith('event:'))
            const dataLines = lines.filter((l) => l.startsWith('data:')).map((l) => l.slice(5).trim())
            if (eventLine?.includes('done')) {
              handlers.onDone?.()
              return
            }
            if (!dataLines.length) continue
            try {
              const data = JSON.parse(dataLines.join('\n')) as RunEvent & { event?: string }
              if (data.event === 'done') {
                handlers.onDone?.()
                return
              }
              if (data.id && data.node) handlers.onEvent(data)
            } catch (err) {
              handlers.onError?.(err instanceof Error ? err : new Error('Bad SSE payload'))
            }
          }
        }
        handlers.onDone?.()
      } catch (err) {
        if (ac.signal.aborted) return
        handlers.onError?.(err instanceof Error ? err : new Error('SSE failed'))
        handlers.onDone?.()
      }
    })()

    return () => ac.abort()
  },

  async getAnalytics(): Promise<AnalyticsSummary> {
    return withFallback(
      () => request<AnalyticsSummary>('/api/analytics'),
      async () => {
        await delay(200)
        return mockAnalytics
      },
    )
  },

  async getSettings(): Promise<SettingsState> {
    return withFallback(
      () => request<SettingsState>('/api/settings'),
      async () => {
        await delay(150)
        return mockSettings
      },
    )
  },

  async updateSettings(patch: Partial<SettingsState>): Promise<SettingsState> {
    return withFallback(
      () =>
        request<SettingsState>('/api/settings', {
          method: 'PATCH',
          body: patch,
        }),
      async () => {
        await delay(200)
        return { ...mockSettings, ...patch }
      },
    )
  },

  async listMemory(): Promise<MemoryItem[]> {
    return withFallback(
      () => request<MemoryItem[]>('/api/memory'),
      async () => {
        await delay(150)
        return [...mockMemory]
      },
    )
  },

  async deleteMemory(id: string): Promise<void> {
    return withFallback(
      () => request<void>(`/api/memory/${encodeURIComponent(id)}`, { method: 'DELETE' }),
      async () => {
        await delay(150)
      },
    )
  },

  async resetDemo(): Promise<{
    ok: boolean
    restored_skipped_jobs: number
    settings: SettingsState
    memory: MemoryItem[]
    message: string
  }> {
    return withFallback(
      () =>
        request('/api/demo/reset', {
          method: 'POST',
          body: {},
        }),
      async () => {
        await delay(200)
        return {
          ok: true,
          restored_skipped_jobs: 0,
          settings: mockSettings,
          memory: [...mockMemory],
          message: 'Demo reset (mock).',
        }
      },
    )
  },

  async toggleUpworkConnector(connect: boolean): Promise<{
    ok: boolean
    connected_accounts: SettingsState['connected_accounts']
    marketplace_mode: string
    message: string
    how_live_works?: string
  }> {
    return withFallback(
      () =>
        request('/api/settings/connectors/upwork', {
          method: 'POST',
          body: { connect },
        }),
      async () => {
        await delay(150)
        const accounts = mockSettings.connected_accounts.map((a) =>
          a.provider === 'upwork'
            ? { ...a, status: connect ? 'connected' : 'not_connected' }
            : a,
        )
        return {
          ok: true,
          connected_accounts: accounts,
          marketplace_mode: connect ? 'upwork_demo' : 'gigsim',
          message: connect ? 'Upwork demo connector on (mock).' : 'Upwork disconnected (mock).',
          how_live_works:
            'Live Upwork needs OAuth app credentials; demo mode never calls Upwork.',
        }
      },
    )
  },

  /** X3 Portfolio builder — GitHub login → draft case studies */
  async importGithubPortfolio(
    github_login: string,
    max_repos = 8,
  ): Promise<{ github_login: string; cases: { id: string; title: string; skills: string[] }[]; saved_to?: string; error?: string }> {
    return withFallback(
      () =>
        request('/api/settings/portfolio/github', {
          method: 'POST',
          body: { github_login, max_repos },
        }),
      async () => {
        await delay(400)
        return {
          github_login,
          cases: [
            {
              id: `gh-${github_login}-demo`,
              title: 'demo-repo',
              skills: ['TypeScript'],
            },
          ],
          saved_to: '(mock)',
        }
      },
    )
  },
}

export type { UserProfile }
