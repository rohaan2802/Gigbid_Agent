import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import type { AutonomyLevel, MemoryItem, SettingsState } from '../types'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'

const fieldClass =
  'mt-1 w-full min-h-11 rounded-md border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2.5 text-base'

export function SettingsPage() {
  const [settings, setSettings] = useState<SettingsState | null>(null)
  const [memory, setMemory] = useState<MemoryItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState<string | null>(null)
  const [githubLogin, setGithubLogin] = useState('')
  const [githubBusy, setGithubBusy] = useState(false)
  const [githubMsg, setGithubMsg] = useState<string | null>(null)
  const [resetBusy, setResetBusy] = useState(false)
  const [upworkBusy, setUpworkBusy] = useState(false)
  const [connectorMsg, setConnectorMsg] = useState<string | null>(null)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const [s, m] = await Promise.all([api.getSettings(), api.listMemory()])
      setSettings({
        ...s,
        llm_model: s.llm_model || 'qwen/qwen3.8-flash',
        model_profile: s.model_profile || 'open',
        available_models: s.available_models?.length
          ? s.available_models
          : [
              {
                id: 'qwen/qwen3.8-flash',
                label: 'Qwen3.8 Flash (open / fast)',
                profile: 'open',
              },
            ],
      })
      setMemory(m)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load settings')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  async function save() {
    if (!settings) return
    setSaved(null)
    const next = await api.updateSettings(settings)
    setSettings(next)
    setSaved('Settings saved.')
  }

  async function removeMemory(id: string) {
    await api.deleteMemory(id)
    setMemory((prev) => prev.filter((m) => m.id !== id))
  }

  async function resetDemo() {
    if (
      !window.confirm(
        'Full demo reset? Settings, memory, pipeline, messages, skips, local runs, and X3 GitHub folders under data/personas/_github/ will be cleared.',
      )
    ) {
      return
    }
    setResetBusy(true)
    setSaved(null)
    setGithubMsg(null)
    setGithubLogin('')
    try {
      const res = await api.resetDemo()
      await load()
      setSaved(
        res.message ||
          'Demo reset to start defaults (including X3 _github folders removed).',
      )
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Demo reset failed')
    } finally {
      setResetBusy(false)
    }
  }

  async function importGithub() {
    const login = githubLogin.trim().replace(/^@/, '')
    if (!login) return
    setGithubBusy(true)
    setGithubMsg(null)
    try {
      const res = await api.importGithubPortfolio(login, 6)
      if (res.error) {
        setGithubMsg(`Failed: ${res.error}`)
      } else {
        const where = res.saved_to
          ? ` Saved on server at: ${res.saved_to}`
          : ''
        const titles = (res.cases || [])
          .slice(0, 4)
          .map((c) => c.title)
          .filter(Boolean)
        const sample = titles.length
          ? ` Cases: ${titles.join(', ')}${(res.cases?.length || 0) > 4 ? '…' : ''}.`
          : ''
        setGithubMsg(
          `Imported ${res.cases?.length ?? 0} case studies from @${res.github_login} (X3).${where}${sample}`,
        )
      }
    } catch (err) {
      setGithubMsg(err instanceof Error ? err.message : 'GitHub import failed')
    } finally {
      setGithubBusy(false)
    }
  }

  async function toggleUpwork(connect: boolean) {
    setUpworkBusy(true)
    setConnectorMsg(null)
    try {
      const res = await api.toggleUpworkConnector(connect)
      setSettings((prev) =>
        prev
          ? {
              ...prev,
              connected_accounts: res.connected_accounts,
              marketplace_mode: res.marketplace_mode,
            }
          : prev,
      )
      setConnectorMsg(
        res.how_live_works ? `${res.message} ${res.how_live_works}` : res.message,
      )
    } catch (err) {
      setConnectorMsg(err instanceof Error ? err.message : 'Connector update failed')
    } finally {
      setUpworkBusy(false)
    }
  }

  if (loading) return <LoadingState label="Loading settings…" />
  if (error) return <ErrorState detail={error} onRetry={() => void load()} />
  if (!settings) return <ErrorState title="Settings unavailable" />

  return (
    <div className="animate-rise settings-page mx-auto w-full max-w-5xl space-y-6 sm:space-y-8">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between sm:gap-4">
        <div className="min-w-0">
          <h1 className="font-display text-2xl text-[var(--color-ink)] sm:text-3xl">Settings</h1>
          <p className="mt-1 text-sm leading-relaxed text-[var(--color-muted)]">
            Autonomy, budgets, accounts, and memory
            {settings.skipped_job_count
              ? ` · ${settings.skipped_job_count} job(s) currently skipped/hidden`
              : ''}
          </p>
        </div>
        <button
          type="button"
          data-testid="reset-demo"
          disabled={resetBusy}
          onClick={() => void resetDemo()}
          className="w-full min-h-11 shrink-0 border border-[var(--color-line)] px-4 py-2.5 text-sm font-semibold hover:border-[var(--color-danger)] hover:text-[var(--color-danger)] disabled:opacity-50 sm:w-auto"
        >
          {resetBusy ? 'Resetting…' : 'Reset demo'}
        </button>
      </header>

      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2 lg:gap-8">
        <div className="surface-panel space-y-4 rounded-xl p-4 sm:p-5">
          <h2 className="font-display text-lg sm:text-xl">Model & autonomy</h2>

          <label className="block text-base">
            <span className="font-medium">LLM model</span>
            <select
              data-testid="llm-model-select"
              value={settings.llm_model}
              onChange={(e) => {
                const id = e.target.value
                const opt = settings.available_models.find((m) => m.id === id)
                setSettings({
                  ...settings,
                  llm_model: id,
                  model_profile: (opt?.profile as 'open' | 'paid') || settings.model_profile,
                })
              }}
              className={fieldClass}
            >
              {(settings.available_models?.length
                ? settings.available_models
                : [{ id: settings.llm_model, label: settings.llm_model, profile: 'open' }]
              ).map((m) => (
                <option key={m.id} value={m.id}>
                  {m.label}
                </option>
              ))}
            </select>
            <span className="mt-1 block text-sm leading-relaxed text-[var(--color-muted)]">
              {settings.llm_configured
                ? 'API key detected — Studio cover letters polish via this model (OpenRouter → Gemini → offline).'
                : 'No API key — Studio uses offline templates until a key is set.'}
              {settings.llm_last_provider
                ? ` Last call: ${settings.llm_last_provider}.`
                : ' Open a job → Studio once to see last provider.'}
            </span>
          </label>

          <label className="block text-base">
            <span className="font-medium">Model profile</span>
            <select
              value={settings.model_profile}
              onChange={(e) =>
                setSettings({ ...settings, model_profile: e.target.value as 'open' | 'paid' })
              }
              className={fieldClass}
            >
              <option value="open">open (cheaper / local-friendly)</option>
              <option value="paid">paid (stronger APIs)</option>
            </select>
          </label>

          <label className="block text-base">
            <span className="font-medium">Autonomy level</span>
            <select
              value={settings.autonomy}
              onChange={(e) =>
                setSettings({ ...settings, autonomy: e.target.value as AutonomyLevel })
              }
              className={fieldClass}
            >
              <option value="suggest">Suggest only</option>
              <option value="draft">Draft proposals (approve to send)</option>
              <option value="auto_skip_low_fit">Auto-skip low-fit / high-risk</option>
            </select>
            <span className="mt-1 block text-sm leading-relaxed text-[var(--color-muted)]">
              {settings.autonomy === 'suggest'
                ? 'Suggest: ranks bid/skip/review; you decide. LLM still polishes if you open Studio.'
                : settings.autonomy === 'auto_skip_low_fit'
                  ? 'Auto-skip: high-risk jobs leave Inbox automatically. LLM still used when you draft the rest.'
                  : 'Draft (default): agent writes proposal drafts; you approve before send. LLM polishes cover letters.'}
            </span>
          </label>

          <label className="block text-base">
            <span className="font-medium">Weekly Connects budget</span>
            <input
              type="number"
              min={0}
              inputMode="numeric"
              value={settings.weekly_connects_budget}
              onChange={(e) =>
                setSettings({ ...settings, weekly_connects_budget: Number(e.target.value) })
              }
              className={fieldClass}
            />
          </label>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <label className="block text-base">
              <span className="font-medium">Hourly rate ($)</span>
              <input
                type="number"
                inputMode="decimal"
                value={settings.hourly_rate_usd}
                onChange={(e) =>
                  setSettings({ ...settings, hourly_rate_usd: Number(e.target.value) })
                }
                className={fieldClass}
              />
            </label>
            <label className="block text-base">
              <span className="font-medium">Project floor ($)</span>
              <input
                type="number"
                inputMode="decimal"
                value={settings.minimum_project_budget_usd}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    minimum_project_budget_usd: Number(e.target.value),
                  })
                }
                className={fieldClass}
              />
            </label>
          </div>

          <button
            type="button"
            onClick={() => void save()}
            className="btn-primary w-full min-h-11 rounded-md px-4 py-2.5 text-sm font-semibold sm:w-auto"
          >
            Save settings
          </button>
          {saved ? (
            <p className="break-words text-sm text-[var(--color-ok)]" role="status">
              {saved}
            </p>
          ) : null}
        </div>

        <div className="space-y-4 sm:space-y-5">
          <div className="surface-panel rounded-xl p-4 sm:p-5">
            <h2 className="font-display text-lg sm:text-xl">Saved searches</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {settings.saved_searches.map((s) => (
                <li
                  key={s.id}
                  className="flex flex-col gap-0.5 border-b border-[var(--color-line)] py-2.5 last:border-0 sm:flex-row sm:items-baseline sm:gap-2"
                >
                  <span className="font-medium break-words">{s.query}</span>
                  <span className="text-[var(--color-muted)]">{s.schedule}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="surface-panel rounded-xl p-4 sm:p-5">
            <h2 className="font-display text-lg sm:text-xl">Connected accounts</h2>
            <p className="mt-1 text-sm leading-relaxed text-[var(--color-muted)]">
              Mode: {settings.marketplace_mode || 'gigsim'}. “Connect demo” is a local role-play —
              it does <strong>not</strong> log into real Upwork or need your Upwork password. Jobs
              stay GigSim data with an Upwork label; proposals/messages never leave this app.
            </p>
            <ul className="mt-3 space-y-2 text-sm">
              {settings.connected_accounts.map((a) => (
                <li
                  key={a.provider}
                  className="flex flex-col gap-2 border-b border-[var(--color-line)] py-3 last:border-0 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between"
                >
                  <div className="flex min-w-0 items-center justify-between gap-2 sm:contents">
                    <span className="font-medium capitalize">{a.provider}</span>
                    <span className="text-[var(--color-muted)]">{a.status}</span>
                  </div>
                  {a.provider === 'upwork' ? (
                    <button
                      type="button"
                      disabled={upworkBusy}
                      data-testid="upwork-connector-btn"
                      onClick={() => void toggleUpwork(a.status !== 'connected')}
                      className="w-full min-h-11 border border-[var(--color-line)] px-3 py-2 text-sm font-semibold hover:border-[var(--color-teal)] disabled:opacity-50 sm:w-auto sm:min-h-0 sm:py-1 sm:text-xs"
                    >
                      {upworkBusy
                        ? '…'
                        : a.status === 'connected'
                          ? 'Disconnect demo'
                          : 'Connect demo'}
                    </button>
                  ) : null}
                </li>
              ))}
            </ul>
            {connectorMsg ? (
              <p className="mt-2 break-words text-sm text-[var(--color-muted)]" role="status">
                {connectorMsg}
              </p>
            ) : null}
          </div>

          <div className="surface-panel rounded-xl p-4 sm:p-5" data-testid="portfolio-mcp-install">
            <h2 className="font-display text-lg sm:text-xl">Portfolio MCP (X3)</h2>
            <p className="mt-1 text-sm leading-relaxed text-[var(--color-muted)]">
              Published from this same GigBid repo — no separate package repo. Use locally or via
              uvx after push.
            </p>
            <pre className="mt-3 max-w-full overflow-x-auto whitespace-pre-wrap break-all rounded-md border border-[var(--color-line)] bg-[var(--color-surface-muted)] p-3 text-xs leading-relaxed sm:break-normal sm:whitespace-pre">
              {settings.portfolio_mcp?.local ||
                'python -m mcp_servers.portfolio.server'}
              {'\n'}
              {settings.portfolio_mcp?.uvx ||
                'uvx --from git+https://github.com/rohaan2802/Gigbid_Agent.git gigbid-portfolio-mcp'}
            </pre>
            <p className="mt-2 text-xs leading-relaxed text-[var(--color-muted)]">
              Tools:{' '}
              {(settings.portfolio_mcp?.tools || []).join(', ') ||
                'search_evidence, get_case_study, list_skills, github_to_case_studies'}
            </p>
          </div>

          <div className="surface-panel rounded-xl p-4 sm:p-5" data-testid="x3-github-import">
            <h2 className="font-display text-lg sm:text-xl">X3 · Portfolio builder</h2>
            <p className="mt-1 text-sm leading-relaxed text-[var(--color-muted)]">
              Pull public GitHub repos + README excerpts into draft case studies for bidding
              evidence.
            </p>
            <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
              <input
                value={githubLogin}
                onChange={(e) => setGithubLogin(e.target.value)}
                placeholder="GitHub username"
                className={`${fieldClass} min-w-0 flex-1`}
                data-testid="github-login-input"
                autoCapitalize="none"
                autoCorrect="off"
                spellCheck={false}
              />
              <button
                type="button"
                disabled={githubBusy}
                onClick={() => void importGithub()}
                className="min-h-11 w-full bg-[var(--color-ink)] px-4 py-2.5 text-sm font-semibold text-[var(--color-on-accent)] disabled:opacity-50 sm:w-auto"
                data-testid="github-import-btn"
              >
                {githubBusy ? 'Importing…' : 'Import repos'}
              </button>
            </div>
            {githubMsg ? (
              <p
                className="mt-2 break-words text-sm text-[var(--color-ok)]"
                role="status"
                data-testid="github-import-status"
              >
                {githubMsg}
              </p>
            ) : null}
            <p className="mt-2 text-xs leading-relaxed text-[var(--color-muted)]">
              Files land under <code className="break-all">data/personas/_github/&lt;username&gt;/</code>{' '}
              on this machine (local PC or Render container) — not pushed to GitHub. Settings →{' '}
              <strong>Reset demo</strong> deletes those username folders too.
            </p>
          </div>
        </div>
      </section>

      <section className="surface-panel rounded-xl p-4 sm:p-5">
        <h2 className="font-display text-lg sm:text-xl">Memory viewer</h2>
        <p className="mt-1 text-sm leading-relaxed text-[var(--color-muted)]">
          Long-term preferences from promotion rules (plus demo seeds). Skip the same risk flag on 3
          different jobs, or Mark won twice with overlapping skills, to promote new items. Delete
          anything you do not want kept.
        </p>
        <ul className="mt-4 divide-y divide-[var(--color-line)] border-y border-[var(--color-line)]">
          {memory.map((m) => (
            <li
              key={m.id}
              className="flex flex-col gap-2 py-3 sm:flex-row sm:flex-wrap sm:items-start sm:justify-between sm:gap-3"
            >
              <div className="min-w-0 flex-1">
                <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                  {m.kind} · {m.source}
                </p>
                <p className="mt-1 break-words text-sm text-[var(--color-ink)]">{m.content}</p>
              </div>
              <button
                type="button"
                data-testid="delete-memory"
                onClick={() => void removeMemory(m.id)}
                className="min-h-11 w-full rounded-md border border-[var(--color-line)] px-3 py-2 text-sm font-medium text-[var(--color-danger)] hover:border-[var(--color-danger)] sm:w-auto sm:min-h-0 sm:border-0 sm:px-0 sm:py-0 sm:hover:underline"
              >
                Delete
              </button>
            </li>
          ))}
          {memory.length === 0 ? (
            <li className="py-6 text-sm text-[var(--color-muted)]">No memory items.</li>
          ) : null}
        </ul>
      </section>
    </div>
  )
}
