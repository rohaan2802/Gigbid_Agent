import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import type { AutonomyLevel, MemoryItem, SettingsState } from '../types'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'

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

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const [s, m] = await Promise.all([api.getSettings(), api.listMemory()])
      setSettings({
        ...s,
        llm_model: s.llm_model || 'qwen/qwen-2.5-7b-instruct',
        model_profile: s.model_profile || 'open',
        available_models: s.available_models?.length
          ? s.available_models
          : [
              {
                id: 'qwen/qwen-2.5-7b-instruct',
                label: 'Qwen 2.5 7B (open / fast)',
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
        'Reset demo? Skipped jobs return to Inbox, settings + memory go back to defaults.',
      )
    ) {
      return
    }
    setResetBusy(true)
    setSaved(null)
    try {
      const res = await api.resetDemo()
      setSettings({
        ...res.settings,
        llm_model: res.settings.llm_model || 'qwen/qwen-2.5-7b-instruct',
        model_profile: res.settings.model_profile || 'open',
        available_models: res.settings.available_models?.length
          ? res.settings.available_models
          : settings?.available_models || [],
      })
      setMemory(res.memory)
      setSaved(res.message || 'Demo reset complete.')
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
        setGithubMsg(
          `Imported ${res.cases?.length ?? 0} case studies from @${res.github_login} (X3).`,
        )
      }
    } catch (err) {
      setGithubMsg(err instanceof Error ? err.message : 'GitHub import failed')
    } finally {
      setGithubBusy(false)
    }
  }

  if (loading) return <LoadingState label="Loading settings…" />
  if (error) return <ErrorState detail={error} onRetry={() => void load()} />
  if (!settings) return <ErrorState title="Settings unavailable" />

  return (
    <div className="animate-rise space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl text-[var(--color-ink)]">Settings</h1>
          <p className="mt-1 text-sm text-[var(--color-muted)]">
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
          className="border border-[var(--color-line)] px-4 py-2 text-sm font-semibold hover:border-[var(--color-danger)] hover:text-[var(--color-danger)] disabled:opacity-50"
        >
          {resetBusy ? 'Resetting…' : 'Reset demo'}
        </button>
      </header>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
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
              className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2.5"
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
            <span className="mt-1 block text-sm text-[var(--color-muted)]">
              {settings.llm_configured
                ? 'API key detected — open models via OpenRouter; paid need OpenRouter credits. Failover: OpenRouter → Gemini → offline.'
                : 'No API key — agents run in offline heuristic mode until a key is set.'}
            </span>
          </label>

          <label className="block text-base">
            <span className="font-medium">Model profile</span>
            <select
              value={settings.model_profile}
              onChange={(e) =>
                setSettings({ ...settings, model_profile: e.target.value as 'open' | 'paid' })
              }
              className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2.5"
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
              className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2.5"
            >
              <option value="suggest">Suggest only</option>
              <option value="draft">Draft proposals (approve to send)</option>
              <option value="auto_skip_low_fit">Auto-skip low-fit / high-risk</option>
            </select>
          </label>

          <label className="block text-sm">
            <span className="font-medium">Weekly Connects budget</span>
            <input
              type="number"
              min={0}
              value={settings.weekly_connects_budget}
              onChange={(e) =>
                setSettings({ ...settings, weekly_connects_budget: Number(e.target.value) })
              }
              className="mt-1 w-full border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2"
            />
          </label>

          <div className="grid grid-cols-2 gap-3">
            <label className="block text-sm">
              <span className="font-medium">Hourly rate ($)</span>
              <input
                type="number"
                value={settings.hourly_rate_usd}
                onChange={(e) =>
                  setSettings({ ...settings, hourly_rate_usd: Number(e.target.value) })
                }
                className="mt-1 w-full border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2"
              />
            </label>
            <label className="block text-sm">
              <span className="font-medium">Project floor ($)</span>
              <input
                type="number"
                value={settings.minimum_project_budget_usd}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    minimum_project_budget_usd: Number(e.target.value),
                  })
                }
                className="mt-1 w-full border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2"
              />
            </label>
          </div>

          <button
            type="button"
            onClick={() => void save()}
            className="bg-[var(--color-teal)] px-4 py-2 text-sm font-semibold text-[var(--color-on-accent)] hover:bg-[var(--color-teal-deep)]"
          >
            Save settings
          </button>
          {saved ? (
            <p className="text-sm text-[var(--color-ok)]" role="status">
              {saved}
            </p>
          ) : null}
        </div>

        <div className="space-y-6">
          <div>
            <h2 className="font-display text-xl">Saved searches</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {settings.saved_searches.map((s) => (
                <li key={s.id} className="border-b border-[var(--color-line)] py-2">
                  <span className="font-medium">{s.query}</span>
                  <span className="ml-2 text-[var(--color-muted)]">{s.schedule}</span>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <h2 className="font-display text-xl">Connected accounts</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {settings.connected_accounts.map((a) => (
                <li key={a.provider} className="flex justify-between border-b border-[var(--color-line)] py-2">
                  <span className="font-medium capitalize">{a.provider}</span>
                  <span className="text-[var(--color-muted)]">{a.status}</span>
                </li>
              ))}
            </ul>
          </div>

          <div data-testid="x3-github-import">
            <h2 className="font-display text-xl">X3 · Portfolio builder</h2>
            <p className="mt-1 text-sm text-[var(--color-muted)]">
              Pull public GitHub repos + README excerpts into draft case studies for bidding evidence.
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              <input
                value={githubLogin}
                onChange={(e) => setGithubLogin(e.target.value)}
                placeholder="GitHub username"
                className="min-w-[12rem] flex-1 border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2 text-sm"
                data-testid="github-login-input"
              />
              <button
                type="button"
                disabled={githubBusy}
                onClick={() => void importGithub()}
                className="bg-[var(--color-ink)] px-4 py-2 text-sm font-semibold text-[var(--color-on-accent)] disabled:opacity-50"
                data-testid="github-import-btn"
              >
                {githubBusy ? 'Importing…' : 'Import repos'}
              </button>
            </div>
            {githubMsg ? (
              <p className="mt-2 text-sm text-[var(--color-ok)]" role="status">
                {githubMsg}
              </p>
            ) : null}
          </div>
        </div>
      </section>

      <section>
        <h2 className="font-display text-xl">Memory viewer</h2>
        <p className="mt-1 text-sm text-[var(--color-muted)]">
          Long-term preferences from promotion rules (plus demo seeds). Skip the same risk flag on
          3 different jobs, or Mark won twice with overlapping skills, to promote new items. Delete
          anything you do not want kept.
        </p>
        <ul className="mt-4 divide-y divide-[var(--color-line)] border-y border-[var(--color-line)]">
          {memory.map((m) => (
            <li key={m.id} className="flex flex-wrap items-start justify-between gap-3 py-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                  {m.kind} · {m.source}
                </p>
                <p className="mt-1 text-sm text-[var(--color-ink)]">{m.content}</p>
              </div>
              <button
                type="button"
                data-testid="delete-memory"
                onClick={() => void removeMemory(m.id)}
                className="text-sm font-medium text-[var(--color-danger)] hover:underline"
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
