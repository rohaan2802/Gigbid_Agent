import { useEffect, useMemo, useState, type FormEvent } from 'react'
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
  const [searchInput, setSearchInput] = useState('')
  const [activeQuery, setActiveQuery] = useState('')
  const [searchNote, setSearchNote] = useState<string | null>(null)
  const [skippedCount, setSkippedCount] = useState(0)

  async function load(query = activeQuery) {
    setLoading(true)
    setError(null)
    try {
      const [listed, settings] = await Promise.all([
        api.listJobs(query || undefined),
        api.getSettings().catch(() => null),
      ])
      setJobs(listed)
      setSkippedCount(settings?.skipped_job_count ?? 0)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load inbox')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps -- initial load only
  }, [])

  const visible = useMemo(
    () => (filter === 'all' ? jobs : jobs.filter((j) => j.recommended_action === filter)),
    [jobs, filter],
  )

  async function runSearch(e?: FormEvent) {
    e?.preventDefault()
    const q = searchInput.trim()
    setActiveQuery(q)
    setSearchNote(q ? `Saved “${q}” under Settings → Saved searches` : null)
    setLoading(true)
    setError(null)
    try {
      setJobs(await api.listJobs(q || undefined))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to search jobs')
    } finally {
      setLoading(false)
    }
  }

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
      <header className="flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:items-end sm:justify-between sm:gap-4">
        <div>
          <h1 className="font-display text-2xl text-[var(--color-ink)] sm:text-3xl">Job inbox</h1>
          <p className="mt-1 text-sm text-[var(--color-muted)]">
            Ranked by fit · risk badges · recommended action
          </p>
        </div>
        <div className="flex w-full flex-wrap gap-1 sm:w-auto" role="tablist" aria-label="Filter by recommendation">
          {filters.map((f) => (
            <button
              key={f.id}
              type="button"
              role="tab"
              aria-selected={filter === f.id}
              onClick={() => setFilter(f.id)}
              className={`min-h-10 flex-1 px-3 py-2 text-sm font-medium sm:flex-none sm:py-1.5 ${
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

      <form
        onSubmit={(e) => void runSearch(e)}
        className="mt-4 flex flex-col gap-2 sm:flex-row sm:flex-wrap"
        role="search"
        aria-label="Search GigSim jobs"
      >
        <input
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
          placeholder="Search GigSim jobs (e.g. python, rag, scam)…"
          className="min-h-11 w-full min-w-0 flex-1 border border-[var(--color-line)] bg-[var(--color-surface)] px-3 py-2 text-sm sm:min-w-[12rem]"
          data-testid="inbox-search"
        />
        <button
          type="submit"
          className="min-h-11 w-full bg-[var(--color-ink)] px-4 py-2 text-sm font-semibold text-[var(--color-on-accent)] sm:w-auto"
        >
          Search
        </button>
        {activeQuery ? (
          <button
            type="button"
            className="px-3 py-2 text-sm text-[var(--color-muted)] hover:text-[var(--color-ink)]"
            onClick={() => {
              setSearchInput('')
              setActiveQuery('')
              setSearchNote(null)
              void load('')
            }}
          >
            Clear
          </button>
        ) : null}
      </form>
      {searchNote ? (
        <p className="mt-2 text-xs text-[var(--color-ok)]" role="status">
          {searchNote}
        </p>
      ) : (
        <p className="mt-2 text-xs text-[var(--color-muted)]">
          Tip: skip 3 different jobs with the same risk flag (e.g. scam) → Memory promotes an avoid
          rule. Same job cannot be skipped twice.
        </p>
      )}

      {loading ? <LoadingState label="Loading ranked jobs…" /> : null}
      {error ? <ErrorState detail={error} onRetry={() => void load()} /> : null}

      {!loading && !error && visible.length === 0 ? (
        <EmptyState
          title="No jobs in this view"
          detail={
            skippedCount > 0
              ? `${skippedCount} job(s) you skipped are hidden (not deleted). Settings → Reset demo brings them back. Tip: “Skip” tab = recommended-skip jobs, not your skipped list.`
              : 'Try another search, clear filters, or Settings → Reset demo. “Skip” tab shows recommended-skip jobs only.'
          }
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
