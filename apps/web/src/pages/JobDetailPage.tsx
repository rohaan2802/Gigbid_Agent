import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { api } from '../lib/api'
import { formatPct, formatUsd } from '../lib/format'
import type { JobDetail } from '../types'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { RiskBadge } from '../components/RiskBadge'

export function JobDetailPage() {
  const { id = '' } = useParams()
  const location = useLocation()
  const fromPipeline = (location.state as { from?: string } | null)?.from === 'pipeline'
  const [job, setJob] = useState<JobDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [wonMsg, setWonMsg] = useState<string | null>(null)
  const [wonBusy, setWonBusy] = useState(false)

  async function markWon() {
    if (!job) return
    setWonBusy(true)
    setWonMsg(null)
    try {
      await api.markJobOutcome(job.job_id, 'won')
      setWonMsg('Marked won — after 2 wins with overlapping skills, Memory promotes a preference.')
    } catch (err) {
      setWonMsg(err instanceof Error ? err.message : 'Failed to mark won')
    } finally {
      setWonBusy(false)
    }
  }

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await api.getJob(id)
        if (!cancelled) setJob(data)
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load job')
      } finally {
        if (!cancelled) setLoading(false)
      }
    })()
    return () => {
      cancelled = true
    }
  }, [id])

  if (loading) return <LoadingState label="Loading job detail…" />
  if (error) return <ErrorState detail={error} />
  if (!job) return <ErrorState title="Job not found" />

  return (
    <div className="animate-rise space-y-8">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to={fromPipeline ? '/pipeline' : '/inbox'}
            className="text-sm text-[var(--color-muted)] hover:text-[var(--color-teal-deep)]"
          >
            ← {fromPipeline ? 'Pipeline' : 'Inbox'}
          </Link>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <RiskBadge level={job.risk.level} flags={job.risk.flags} />
            <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
              Recommend · {job.recommended_action}
            </span>
          </div>
          <h1 className="mt-2 font-display text-3xl text-[var(--color-ink)]">{job.title}</h1>
          <p className="mt-1 text-sm text-[var(--color-muted)]">
            {job.client_name} · Fit {formatPct(job.fit_score)} · {job.connects_cost} Connects
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {job.run_id ? (
            <Link
              to={`/runs/${job.run_id}`}
              className="border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2 text-sm font-semibold"
            >
              View run
            </Link>
          ) : null}
          {job.recommended_action !== 'skip' ? (
            <Link
              to={`/studio/${job.job_id}`}
              className="bg-[var(--color-teal)] px-3 py-2 text-sm font-semibold text-[var(--color-on-accent)] hover:bg-[var(--color-teal-deep)]"
            >
              Open studio
            </Link>
          ) : null}
          <button
            type="button"
            disabled={wonBusy}
            onClick={() => void markWon()}
            className="border border-[var(--color-line)] px-3 py-2 text-sm font-semibold hover:border-[var(--color-teal)] disabled:opacity-50"
            data-testid="mark-won"
          >
            {wonBusy ? 'Saving…' : 'Mark won (demo)'}
          </button>
        </div>
      </div>
      {wonMsg ? (
        <p className="text-sm text-[var(--color-ok)]" role="status">
          {wonMsg}
        </p>
      ) : null}

      <section>
        <h2 className="font-display text-xl">JobSpec</h2>
        <dl className="mt-3 grid gap-4 sm:grid-cols-2">
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
              Deliverables
            </dt>
            <dd className="mt-1 text-sm text-[var(--color-ink-soft)]">
              <ul className="list-disc pl-4 space-y-1">
                {job.job_spec.deliverables.map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
            </dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
              Required skills
            </dt>
            <dd className="mt-1 text-sm text-[var(--color-ink-soft)]">
              {job.job_spec.required_skills.join(' · ')}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">Budget</dt>
            <dd className="mt-1 text-sm">
              {formatUsd(job.job_spec.budget_min)} – {formatUsd(job.job_spec.budget_max)}
            </dd>
          </div>
          <div>
            <dt className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
              Timeline
            </dt>
            <dd className="mt-1 text-sm">
              {job.job_spec.timeline_days ? `${job.job_spec.timeline_days} days` : 'Not specified'}
            </dd>
          </div>
        </dl>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <div>
          <h2 className="font-display text-xl">Risk report</h2>
          <p className="mt-2 text-sm text-[var(--color-ink-soft)]">{job.risk.explanation}</p>
          {job.risk.flags.length > 0 ? (
            <ul className="mt-3 space-y-1 text-sm text-[var(--color-danger)]">
              {job.risk.flags.map((f) => (
                <li key={f}>· {f.replaceAll('_', ' ')}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-sm text-[var(--color-ok)]">No risk flags.</p>
          )}
        </div>
        <div>
          <h2 className="font-display text-xl">Price & reasoning</h2>
          <p className="mt-2 font-display text-3xl">{formatUsd(job.price.amount_usd)}</p>
          <p className="mt-2 text-sm text-[var(--color-ink-soft)]">{job.price.rationale}</p>
          <p className="mt-3 text-sm text-[var(--color-ink-soft)]">{job.bid_reasoning}</p>
        </div>
      </section>

      <section>
        <h2 className="font-display text-xl">Requirement → evidence matrix</h2>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[32rem] text-left text-sm">
            <thead>
              <tr className="border-b border-[var(--color-line)] text-xs uppercase tracking-wide text-[var(--color-muted)]">
                <th className="py-2 pr-4 font-semibold">Requirement</th>
                <th className="py-2 pr-4 font-semibold">Evidence</th>
                <th className="py-2 font-semibold">Covered</th>
              </tr>
            </thead>
            <tbody>
              {job.fit.matrix.map((row) => (
                <tr key={row.requirement} className="border-b border-[var(--color-line)] align-top">
                  <td className="py-3 pr-4 font-medium">{row.requirement}</td>
                  <td className="py-3 pr-4 text-[var(--color-ink-soft)]">
                    {row.evidence.length === 0
                      ? '—'
                      : row.evidence.map((e) => e.title).join('; ')}
                  </td>
                  <td className="py-3">
                    <span className={row.covered ? 'text-[var(--color-ok)]' : 'text-[var(--color-danger)]'}>
                      {row.covered ? 'Yes' : 'Gap'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  )
}
