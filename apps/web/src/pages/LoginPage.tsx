import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import type { MarketplaceMode, PersonaId } from '../types'
import { LoadingState } from '../components/LoadingState'
import { ThemeToggle } from '../components/ThemeToggle'

const personas: { id: PersonaId; label: string; blurb: string }[] = [
  { id: 'ai_ml', label: 'AI / ML engineer', blurb: 'Classification, evaluation, open models' },
  { id: 'fullstack', label: 'Full-stack web', blurb: 'APIs, React, shipping product UI' },
  { id: 'data_analyst', label: 'Data analyst', blurb: 'SQL, dashboards, storytelling' },
  { id: 'custom', label: 'Own profile', blurb: 'Upload portfolio later in settings' },
]

const DEMO_EMAIL = 'i222327@nu.edu.pk'
const DEMO_PASSWORD = 'i222327@nu.edu.pk'

function EyeIcon({ open }: { open: boolean }) {
  if (open) {
    return (
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden>
        <path
          d="M3 3l18 18M10.5 10.7a2.5 2.5 0 003.2 3.2M9.9 5.6A10.4 10.4 0 0112 5.5c5 0 9.3 3.1 10.5 7.5a11 11 0 01-1.7 3.3M6.1 6.1A11.3 11.3 0 001.5 13C2.7 17.4 7 20.5 12 20.5c1.7 0 3.3-.4 4.7-1"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    )
  }
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden>
      <path
        d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinejoin="round"
      />
      <circle cx="12" cy="12" r="3" stroke="currentColor" strokeWidth="1.75" />
    </svg>
  )
}

export function LoginPage() {
  const { user, loading, login, register, completeOnboarding } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState(DEMO_EMAIL)
  const [password, setPassword] = useState(DEMO_PASSWORD)
  const [displayName, setDisplayName] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [step, setStep] = useState<'login' | 'onboarding'>('login')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const [persona, setPersona] = useState<PersonaId>('ai_ml')
  const [rate, setRate] = useState(35)
  const [floor, setFloor] = useState(200)
  const [connects, setConnects] = useState(60)
  const [marketplace, setMarketplace] = useState<MarketplaceMode>('gigsim')

  if (loading) {
    return (
      <div className="min-h-screen bg-atmosphere flex items-center justify-center">
        <LoadingState label="Preparing login…" />
      </div>
    )
  }

  // Already signed in (reload / browser back to /) → stay in app, not blank login shell
  if (user?.onboarded) {
    return <Navigate to="/inbox" replace />
  }

  const showOnboarding = step === 'onboarding'

  async function onLogin(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const next = await login(email.trim(), password)
      if (next.onboarded) navigate('/inbox', { replace: true })
      else setStep('onboarding')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  async function onRegister(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const next = await register(email.trim(), password, displayName.trim() || undefined)
      if (next.onboarded) navigate('/inbox', { replace: true })
      else setStep('onboarding')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed')
    } finally {
      setBusy(false)
    }
  }

  async function onOnboard(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await completeOnboarding({
        email: email.trim(),
        password,
        persona_id: persona,
        hourly_rate_usd: rate,
        minimum_project_budget_usd: floor,
        weekly_connects_budget: connects,
        marketplace,
      })
      navigate('/inbox', { replace: true })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Onboarding failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-atmosphere">
      <div className="pointer-events-none absolute inset-0 bg-grid-soft" aria-hidden />
      <div className="absolute right-4 top-4 z-10 sm:right-6 sm:top-6">
        <ThemeToggle />
      </div>

      <div className="relative mx-auto flex min-h-screen max-w-6xl flex-col justify-center px-4 py-16 lg:flex-row lg:items-center lg:gap-16">
        <section className="animate-rise max-w-xl">
          <p className="text-xl font-semibold uppercase tracking-[0.16em] text-[var(--color-teal)] sm:text-2xl">
            Freelancer copilot
          </p>
          <h1 className="mt-3 font-display text-4xl leading-[1.08] tracking-tight text-[var(--color-ink)] sm:text-6xl lg:text-7xl">
            GigBid
          </h1>
          <p className="mt-4 max-w-md text-lg leading-relaxed text-[var(--color-ink-soft)] sm:text-2xl">
            Rank jobs, ground proposals in portfolio evidence, and keep every send under your approval.
          </p>
        </section>

        <section className="surface-panel interactive-panel mt-10 w-full max-w-md animate-rise p-6 backdrop-blur-sm lg:mt-0">
          {!showOnboarding ? (
            <>
              <div className="mb-4 flex rounded-lg border border-[var(--color-line)] bg-[var(--color-surface-muted)] p-1">
                <button
                  type="button"
                  className={`flex-1 rounded-md px-3 py-2 text-base font-semibold transition ${
                    mode === 'login'
                      ? 'bg-[var(--color-teal)] text-[var(--color-on-accent)] shadow'
                      : 'text-[var(--color-ink-soft)] hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-ink)]'
                  }`}
                  onClick={() => {
                    setMode('login')
                    setError(null)
                  }}
                >
                  Sign in
                </button>
                <button
                  type="button"
                  className={`flex-1 rounded-md px-3 py-2 text-base font-semibold transition ${
                    mode === 'register'
                      ? 'bg-[var(--color-teal)] text-[var(--color-on-accent)] shadow'
                      : 'text-[var(--color-ink-soft)] hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-ink)]'
                  }`}
                  onClick={() => {
                    setMode('register')
                    setError(null)
                  }}
                >
                  Register
                </button>
              </div>

              <form
                onSubmit={mode === 'login' ? onLogin : onRegister}
                data-testid="login-form"
              >
                <h2 className="font-display text-2xl text-[var(--color-ink)]">
                  {mode === 'login' ? 'Sign in' : 'Create account'}
                </h2>
                <p className="mt-2 text-base text-[var(--color-muted)]" data-testid="reviewer-hint">
                  Demo: <code className="text-[var(--color-teal-deep)]">{DEMO_EMAIL}</code>
                </p>

                {mode === 'register' ? (
                  <label className="mt-5 block text-base">
                    <span className="font-medium">Display name</span>
                    <input
                      type="text"
                      value={displayName}
                      onChange={(e) => setDisplayName(e.target.value)}
                      placeholder="Your name"
                      className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2.5 text-base outline-none transition focus:border-[var(--color-teal)] focus:shadow-[0_0_0_3px_color-mix(in_oklab,var(--color-teal)_28%,transparent)]"
                    />
                  </label>
                ) : null}

                <label className="mt-4 block text-base">
                  <span className="font-medium">Email</span>
                  <input
                    data-testid="login-email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2.5 text-base outline-none transition focus:border-[var(--color-teal)] focus:shadow-[0_0_0_3px_color-mix(in_oklab,var(--color-teal)_28%,transparent)]"
                  />
                </label>

                <label className="mt-3 block text-base">
                  <span className="font-medium">Password</span>
                  <div className="relative mt-1">
                    <input
                      data-testid="login-password"
                      type={showPassword ? 'text' : 'password'}
                      required
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="w-full rounded-md border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2.5 pr-12 text-base outline-none transition focus:border-[var(--color-teal)] focus:shadow-[0_0_0_3px_color-mix(in_oklab,var(--color-teal)_28%,transparent)]"
                    />
                    <button
                      type="button"
                      data-testid="toggle-password"
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      onClick={() => setShowPassword((v) => !v)}
                      className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-[var(--color-muted)] transition hover:bg-[var(--color-surface-hover)] hover:text-[var(--color-teal)]"
                    >
                      <EyeIcon open={showPassword} />
                    </button>
                  </div>
                </label>

                {error ? (
                  <p className="mt-3 text-base text-[var(--color-danger)]" role="alert">
                    {error}
                  </p>
                ) : null}

                <button
                  type="submit"
                  disabled={busy}
                  className="btn-primary mt-5 w-full rounded-md py-3 text-base font-semibold disabled:opacity-50"
                >
                  {busy
                    ? mode === 'login'
                      ? 'Signing in…'
                      : 'Creating…'
                    : mode === 'login'
                      ? 'Continue'
                      : 'Register & enter'}
                </button>
              </form>
            </>
          ) : (
            <form onSubmit={onOnboard} data-testid="onboarding-form">
              <h2 className="font-display text-2xl text-[var(--color-ink)]">Onboarding</h2>
              <p className="mt-2 text-base text-[var(--color-muted)]">
                Choose a persona, rates, and weekly Connects budget.
              </p>

              <fieldset className="mt-5">
                <legend className="text-base font-medium">Persona</legend>
                <div className="mt-2 grid gap-2">
                  {personas.map((p) => (
                    <label
                      key={p.id}
                      className={`flex cursor-pointer gap-3 rounded-md border px-3 py-2.5 text-base transition interactive-row ${
                        persona === p.id
                          ? 'border-[var(--color-teal)] bg-[var(--color-teal-soft)]'
                          : 'border-[var(--color-line)]'
                      }`}
                    >
                      <input
                        type="radio"
                        name="persona"
                        value={p.id}
                        checked={persona === p.id}
                        onChange={() => setPersona(p.id)}
                        className="mt-1"
                      />
                      <span>
                        <span className="block font-semibold">{p.label}</span>
                        <span className="text-[var(--color-muted)]">{p.blurb}</span>
                      </span>
                    </label>
                  ))}
                </div>
              </fieldset>

              <div className="mt-4 grid grid-cols-2 gap-3">
                <label className="text-base">
                  <span className="font-medium">Hourly rate ($)</span>
                  <input
                    data-testid="onboard-rate"
                    type="number"
                    min={1}
                    value={rate}
                    onChange={(e) => setRate(Number(e.target.value))}
                    className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2.5"
                  />
                </label>
                <label className="text-base">
                  <span className="font-medium">Project floor ($)</span>
                  <input
                    type="number"
                    min={0}
                    value={floor}
                    onChange={(e) => setFloor(Number(e.target.value))}
                    className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2.5"
                  />
                </label>
              </div>

              <label className="mt-3 block text-base">
                <span className="font-medium">Weekly Connects budget</span>
                <input
                  data-testid="onboard-connects"
                  type="number"
                  min={0}
                  value={connects}
                  onChange={(e) => setConnects(Number(e.target.value))}
                  className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2.5"
                />
              </label>

              <label className="mt-3 block text-base">
                <span className="font-medium">Marketplace</span>
                <select
                  value={marketplace}
                  onChange={(e) => setMarketplace(e.target.value as MarketplaceMode)}
                  className="mt-1 w-full rounded-md border border-[var(--color-line)] bg-[var(--color-paper)] px-3 py-2.5"
                >
                  <option value="gigsim">GigSim (simulator)</option>
                  <option value="upwork">Upwork (OAuth)</option>
                </select>
              </label>

              {error ? (
                <p className="mt-3 text-base text-[var(--color-danger)]" role="alert">
                  {error}
                </p>
              ) : null}

              <button
                type="submit"
                data-testid="onboard-submit"
                disabled={busy}
                className="btn-primary mt-5 w-full rounded-md py-3 text-base font-semibold disabled:opacity-50"
              >
                {busy ? 'Saving…' : 'Enter GigBid'}
              </button>
            </form>
          )}
        </section>
      </div>
    </div>
  )
}
