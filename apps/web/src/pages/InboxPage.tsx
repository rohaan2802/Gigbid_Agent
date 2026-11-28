import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../lib/api'
import { formatPct, formatUsd } from '../lib/format'
import type { BidDecision, InboxJob } from '../types'
import { EmptyState } from '../components/EmptyState'
import { ErrorState } from '../components/ErrorState'
import { LoadingState } from '../components/LoadingState'
import { RiskBadge } from '../components/RiskBadge'

const filters: { id: 'all' | BidDecision; label: string }[] = [
  { id: 'all', label: 'All' },
  { id: 'bid', label: 'Bid' },
  { id: 'review', label: 'Review' },
  { id: 'skip', label: 'Skip' },
]

export function InboxPage() {
  const [jobs, setJobs] = useState<InboxJob[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState<'all' | BidDecision>('all')
  const [skipping, setSkipping] = useState<string | null>(null)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      setJobs(await api.listJobs())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load inbox')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const visible = useMemo(
    () => (filter === 'all' ? jobs : jobs.filter((j) => j.recommended_action === filter)),
    [jobs, filter],
  )

  async function skip(jobId: string) {
    setSkipping(jobId)
    try {
      await api.skipJob(jobId)
      setJobs((prev) => prev.filter((j) => j.job_id !== jobId))
    } finally {
      setSkipping(null)
    }
  }

  return (
    <div className="animate-rise">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl text-[var(--color-ink)]">Job inbox</h1>
          <p className="mt-1 text-sm text-[var(--color-muted)]">
            Ranked by fit · risk badges · recommended action
          </p>
        </div>
        <div className="flex flex-wrap gap-1" role="tablist" aria-label="Filter by recommendation">
          {filters.map((f) => (
            <button
              key={f.id}
              type="button"
              role="tab"
              aria-selected={filter === f.id}
              onClick={() => setFilter(f.id)}
              className={`px-3 py-1.5 text-sm font-medium ${
                filter === f.id
                  ? 'bg-[var(--color-teal)] text-[var(--color-on-accent)]'
                  : 'text-[var(--color-ink-soft)] hover:bg-[var(--color-paper-deep)]'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </header>

      {loading ? <LoadingState label="Loading ranked jobs…" /> : null}
      {error ? <ErrorState detail={error} onRetry={() => void load()} /> : null}

      {!loading && !error && visible.length === 0 ? (
        <EmptyState
          title="No jobs in this view"
          detail="Scout will queue new matches from your saved searches."
        />
      ) : null}

      <ul className="mt-6 divide-y divide-[var(--color-line)] border-y border-[var(--color-line)]">
        {visible.map((job) => (
          <li key={job.job_id} className="py-5 transition hover:bg-[var(--color-surface)]/50">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <RiskBadge level={job.risk.level} flags={job.risk.flags} />
                  <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-muted)]">
                    {job.recommended_action}
                  </span>
                </div>
                <h2 className="mt-2 font-display text-xl text-[var(--color-ink)]">
                  <Link
                    to={`/jobs/${job.job_id}`}
                    className="hover:text-[var(--color-teal-deep)] focus:text-[var(--color-teal-deep)]"
                  >
                    {job.title}
                  </Link>
                </h2>
                <p className="mt-1 line-clamp-2 text-sm text-[var(--color-ink-soft)]">{job.description}</p>
                <p className="mt-2 text-xs text-[var(--color-muted)]">
                  {job.client_name} · Fit {formatPct(job.fit_score)} · {job.connects_cost} Connects
                </p>
              </div>

              <div className="flex shrink-0 flex-col items-start gap-2 sm:items-end">
                <p className="font-display text-2xl text-[var(--color-ink)]">{formatUsd(job.price.amount_usd)}</p>
                <div className="flex flex-wrap gap-2">
                  <Link
                    to={`/jobs/${job.job_id}`}
                    className="border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-1.5 text-sm font-semibold hover:border-[var(--color-teal)]"
                  >
                    Open
                  </Link>
                  {job.recommended_action !== 'skip' ? (
                    <Link
                      to={`/studio/${job.job_id}`}
                      className="bg-[var(--color-teal)] px-3 py-1.5 text-sm font-semibold text-[var(--color-on-accent)] hover:bg-[var(--color-teal-deep)]"
                    >
                      Studio
                    </Link>
                  ) : null}
                  <button
                    type="button"
                    disabled={skipping === job.job_id}
                    onClick={() => void skip(job.job_id)}
                    className="px-3 py-1.5 text-sm font-medium text-[var(--color-muted)] hover:text-[var(--color-danger)]"
                  >
                    {skipping === job.job_id ? 'Skipping…' : 'Skip'}
                  </button>
                </div>
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
